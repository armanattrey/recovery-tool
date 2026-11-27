import os
import sys
import shutil
import json
import time
import fnmatch
from datetime import datetime
from pathlib import Path
from core.config import load_config, save_config, get_recovery_dir

def matches_any(path_name, patterns):
    for pattern in patterns:
        if fnmatch.fnmatch(path_name, pattern):
            return True
        if pattern.endswith("/") and fnmatch.fnmatch(path_name + "/", pattern):
            return True
    return False

def format_relative_time(timestamp):
    elapsed = int(time.time() - timestamp)
    if elapsed < 10:
        return "Just now"
    elif elapsed < 60:
        return f"{elapsed}s ago"
    elif elapsed < 3600:
        mins = elapsed // 60
        return f"{mins}m ago"
    elif elapsed < 86400:
        hours = elapsed // 3600
        return f"{hours}h ago"
    else:
        days = elapsed // 86400
        return f"{days}d ago"

def get_history_path(root_dir=None):
    return get_recovery_dir(root_dir) / "history.json"

def get_history(root_dir=None):
    history_file = get_history_path(root_dir)
    if history_file.exists():
        try:
            with open(history_file, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return []
    return []

def save_history(history, root_dir=None):
    history_file = get_history_path(root_dir)
    with open(history_file, "w", encoding="utf-8") as f:
        json.dump(history, f, indent=2)

def save_checkpoint(label=None, mode="manual", source="cli", root_dir=None):
    if root_dir is None:
        root_dir = os.getcwd()
    
    root_path = Path(root_dir).resolve()
    config = load_config(root_path)
    now = time.time()
    dt = datetime.fromtimestamp(now)
    time_str = dt.strftime("%Y-%m-%d %H:%M:%S")
    cp_id = f"cp_{dt.strftime('%Y%m%d_%H%M%S')}_{int((now % 1) * 1000):03d}"
    
    if not label:
        label = f"Checkpoint at {dt.strftime('%I:%M:%S %p')}"
    
    rec_dir = get_recovery_dir(root_path)
    snapshot_dir = rec_dir / "snapshots" / cp_id
    snapshot_dir.mkdir(parents=True, exist_ok=True)
    
    ignored = config.get("ignored_patterns", [])
    copied_files = []
    
    for item in root_path.iterdir():
        if matches_any(item.name, ignored):
            continue
        dest = snapshot_dir / item.name
        if item.is_dir():
            shutil.copytree(
                item,
                dest,
                ignore=lambda d, files: [f for f in files if matches_any(f, ignored)]
            )
            copied_files.append(f"{item.name}/")
        else:
            shutil.copy2(item, dest)
            copied_files.append(item.name)
            
    checkpoint = {
        "id": cp_id,
        "label": label,
        "mode": mode,
        "source": source,
        "timestamp": now,
        "time_formatted": time_str,
        "files_count": len(copied_files),
        "files": copied_files[:15]
    }
    
    history = get_history(root_path)
    history.insert(0, checkpoint)
    
    # Prune older than max_checkpoints
    max_cp = config.get("max_checkpoints", 50)
    if len(history) > max_cp:
        to_prune = history[max_cp:]
        history = history[:max_cp]
        for old in to_prune:
            old_dir = rec_dir / "snapshots" / old["id"]
            if old_dir.exists():
                shutil.rmtree(old_dir, ignore_errors=True)
                
    save_history(history, root_path)
    return checkpoint

def list_checkpoints(limit=15, root_dir=None):
    if root_dir is None:
        root_dir = os.getcwd()
    history = get_history(root_dir)
    return history[:limit]

def restore_checkpoint(target=None, root_dir=None):
    if root_dir is None:
        root_dir = os.getcwd()
    root_path = Path(root_dir).resolve()
    history = get_history(root_path)
    config = load_config(root_path)
    rec_dir = get_recovery_dir(root_path)
    
    if not history:
        raise ValueError("No checkpoints found in this project. Save one first with 'recovery save'.")
        
    selected_cp = None
    step_offset = 1
    
    # Target resolution:
    # None or "1" -> 1 step back (history[0] or history[1] depending on state)
    # If target is integer string e.g. "2" or "3": step back that many steps
    # If target starts with "HEAD~N": step back N
    # If target is exact cp_id: find by ID
    if target is None or str(target).strip() in ["", "1", "HEAD~1"]:
        step_offset = 1
        if len(history) >= 1:
            selected_cp = history[0]
        else:
            raise ValueError("No previous checkpoint to restore.")
    elif str(target).startswith("HEAD~"):
        try:
            step_offset = int(str(target).replace("HEAD~", ""))
            idx = step_offset - 1
            if 0 <= idx < len(history):
                selected_cp = history[idx]
            else:
                raise ValueError(f"Checkpoint HEAD~{step_offset} is out of range (max available: {len(history)}).")
        except ValueError as e:
            raise e
    elif str(target).isdigit():
        step_offset = int(target)
        idx = step_offset - 1
        if 0 <= idx < len(history):
            selected_cp = history[idx]
        else:
            raise ValueError(f"Step {step_offset} is out of range (max available: {len(history)}).")
    else:
        # Search by ID or label
        for cp in history:
            if cp["id"] == str(target) or cp["label"].lower() == str(target).lower():
                selected_cp = cp
                break
        if not selected_cp:
            raise ValueError(f"No checkpoint found matching '{target}'.")
            
    snapshot_dir = rec_dir / "snapshots" / selected_cp["id"]
    if not snapshot_dir.exists():
        raise FileNotFoundError(f"Snapshot directory for {selected_cp['id']} was not found.")
        
    # Safety first: take auto-snapshot of current state before reverting
    save_checkpoint(
        label=f"Auto: Pre-restore safety backup before restoring to '{selected_cp['label']}'",
        mode="auto",
        source="pre_restore_safety",
        root_dir=root_path
    )
    
    ignored = config.get("ignored_patterns", [])
    
    # Remove current untracked non-ignored files
    for item in root_path.iterdir():
        if matches_any(item.name, ignored):
            continue
        if item.is_dir():
            shutil.rmtree(item, ignore_errors=True)
        else:
            try:
                item.unlink()
            except Exception:
                pass
                
    # Copy from snapshot
    for item in snapshot_dir.iterdir():
        dest = root_path / item.name
        if item.is_dir():
            shutil.copytree(item, dest)
        else:
            shutil.copy2(item, dest)
            
    return selected_cp

def run_init_wizard(root_dir=None, interactive=True):
    if root_dir is None:
        root_dir = os.getcwd()
    root_path = Path(root_dir).resolve()
    config = load_config(root_path)
    
    print("\n🛡️  Recovery Tool Setup Wizard")
    print("================================")
    print("Protect your codebase from accidental AI code regressions.\n")
    
    if not interactive:
        save_config(config, root_path)
        return config
        
    # Question 1: Mode
    print("Question 1: Operating Mode")
    print("  [A] Automatic (Recommended) - Automatically captures checkpoints before AI edits and prompts.")
    print("  [M] Manual - Checkpoints are only created when you or the AI explicitly request them.")
    choice_mode = input("Select mode [A/M] (default: A): ").strip().upper()
    if choice_mode == "M":
        config["mode"] = "manual"
        config["auto_before_edits"] = False
    else:
        config["mode"] = "auto"
        config["auto_before_edits"] = True
        
    # Question 2: Periodic Background Snapshots
    print("\nQuestion 2: Periodic Time-Based Snapshots")
    print("  Would you like periodic background snapshots while you work (e.g., every 5 minutes)?")
    choice_periodic = input("Enable periodic checkpoints? [y/N] (default: N): ").strip().lower()
    if choice_periodic in ["y", "yes"]:
        config["periodic_enabled"] = True
        interval_input = input("Interval in minutes (default: 5): ").strip()
        try:
            mins = int(interval_input) if interval_input else 5
            config["periodic_interval_seconds"] = max(60, mins * 60)
        except ValueError:
            config["periodic_interval_seconds"] = 300
    else:
        config["periodic_enabled"] = False
        
    save_config(config, root_path)
    
    # Save initial baseline checkpoint
    save_checkpoint(
        label="Initial baseline checkpoint upon setup",
        mode=config["mode"],
        source="init_wizard",
        root_dir=root_path
    )
    
    print("\n✓ Configuration saved to .recovery/config.json")
    print("✓ Initial baseline checkpoint captured.")
    print(f"✓ Mode: {config['mode'].upper()} (Auto-snapshot: {config['auto_before_edits']})")
    print("✓ Ready! Use 'recovery save' or 'recovery restore' anytime.\n")
    return config
