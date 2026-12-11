import os
import shutil
import json
import time
import fnmatch
import fcntl
import math
import re
import uuid
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from core.config import load_config, save_config, get_recovery_dir, write_json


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
        return f"{elapsed // 60}m ago"
    elif elapsed < 86400:
        return f"{elapsed // 3600}h ago"
    return f"{elapsed // 86400}d ago"


def get_history_path(root_dir=None):
    path = get_recovery_dir(root_dir) / "history.json"
    if path.is_symlink():
        raise ValueError("Recovery history must be a regular file, not a symbolic link.")
    return path


def get_history(root_dir=None):
    history_file = get_history_path(root_dir)
    if not history_file.exists():
        return []
    try:
        history = json.loads(history_file.read_text(encoding="utf-8"))
    except (ValueError, OSError) as error:
        raise ValueError(f"Cannot read recovery history at {history_file}: {error}") from error
    if not isinstance(history, list):
        raise ValueError("Recovery history must contain a list of checkpoints.")
    seen = set()
    for checkpoint in history:
        if not isinstance(checkpoint, dict):
            raise ValueError("Invalid checkpoint in recovery history.")
        identifier = checkpoint.get("id")
        timestamp = checkpoint.get("timestamp")
        if (
            not isinstance(identifier, str)
            or not re.fullmatch(r"cp_[A-Za-z0-9_-]+", identifier)
            or identifier in seen
            or not isinstance(checkpoint.get("label"), str)
            or not isinstance(timestamp, (int, float))
            or isinstance(timestamp, bool)
            or not math.isfinite(timestamp)
        ):
            raise ValueError("Invalid checkpoint metadata in recovery history.")
        seen.add(identifier)
    return history


def save_history(history, root_dir=None):
    write_json(get_history_path(root_dir), history)


@contextmanager
def _project_lock(root_path):
    lock_path = get_recovery_dir(root_path) / "lock"
    descriptor = os.open(lock_path, os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
    with os.fdopen(descriptor, "a") as lock_file:
        fcntl.flock(lock_file, fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(lock_file, fcntl.LOCK_UN)


def _snapshot_root(root_path):
    snapshots = get_recovery_dir(root_path) / "snapshots"
    if snapshots.is_symlink():
        raise ValueError("Recovery snapshots directory must not be a symbolic link.")
    snapshots.mkdir(exist_ok=True)
    return snapshots


def _prune_history(history, root_path, maximum):
    retained = history[:maximum]
    # Publish retained history first so interrupted pruning leaves only extra files.
    save_history(retained, root_path)
    for checkpoint in history[maximum:]:
        snapshot = _snapshot_root(root_path) / checkpoint["id"]
        if snapshot.is_symlink():
            snapshot.unlink()
        elif snapshot.exists():
            shutil.rmtree(snapshot)


def _save_checkpoint(label, mode, source, root_path, prune=True):
    config = load_config(root_path)
    history = get_history(root_path)
    now = time.time()
    dt = datetime.fromtimestamp(now)
    identifier = "cp_" + uuid.uuid4().hex
    snapshot_dir = _snapshot_root(root_path) / identifier
    snapshot_dir.mkdir()
    ignored = config["ignored_patterns"]
    copied_files = []
    try:
        for item in root_path.iterdir():
            if matches_any(item.name, ignored):
                continue
            destination = snapshot_dir / item.name
            if item.is_dir() and not item.is_symlink():
                shutil.copytree(
                    item, destination, symlinks=True,
                    ignore=lambda directory, names: [name for name in names if matches_any(name, ignored)],
                )
                copied_files.append(f"{item.name}/")
            else:
                shutil.copy2(item, destination, follow_symlinks=False)
                copied_files.append(item.name)
    except BaseException:
        shutil.rmtree(snapshot_dir)
        raise
    checkpoint = {
        "id": identifier,
        "label": label or f"Checkpoint at {dt.strftime('%I:%M:%S %p')}",
        "mode": mode,
        "source": source,
        "timestamp": now,
        "time_formatted": dt.strftime("%Y-%m-%d %H:%M:%S"),
        "files_count": len(copied_files),
        "files": copied_files[:15],
    }
    history.insert(0, checkpoint)
    # A complete snapshot remains recoverable by path if publishing history fails.
    if prune:
        _prune_history(history, root_path, config["max_checkpoints"])
    else:
        save_history(history, root_path)
    return checkpoint


def save_checkpoint(label=None, mode="manual", source="cli", root_dir=None):
    root_path = Path(root_dir or os.getcwd()).resolve()
    with _project_lock(root_path):
        return _save_checkpoint(label, mode, source, root_path)


def list_checkpoints(limit=15, root_dir=None):
    history = get_history(root_dir)
    return history[:limit]


def _contains_ignored(directory, ignored):
    for item in directory.iterdir():
        if matches_any(item.name, ignored):
            return True
        if item.is_dir() and not item.is_symlink() and _contains_ignored(item, ignored):
            return True
    return False


def _check_restore_conflicts(snapshot, destination, ignored):
    for source in snapshot.iterdir():
        if matches_any(source.name, ignored):
            continue
        target = destination / source.name
        source_is_directory = source.is_dir() and not source.is_symlink()
        target_is_directory = target.is_dir() and not target.is_symlink()
        if target_is_directory:
            if source_is_directory:
                _check_restore_conflicts(source, target, ignored)
            elif _contains_ignored(target, ignored):
                raise ValueError(f"Cannot replace {target} because it contains ignored files.")


def _remove_tracked(path, ignored):
    if path.is_dir() and not path.is_symlink():
        for child in path.iterdir():
            if not matches_any(child.name, ignored):
                _remove_tracked(child, ignored)
        if not any(path.iterdir()):
            path.rmdir()
    else:
        path.unlink()


def _restore_tree(snapshot, destination, ignored):
    source_names = {item.name for item in snapshot.iterdir()}
    for target in destination.iterdir():
        if not matches_any(target.name, ignored) and target.name not in source_names:
            _remove_tracked(target, ignored)
    for source in snapshot.iterdir():
        if matches_any(source.name, ignored):
            continue
        target = destination / source.name
        source_is_directory = source.is_dir() and not source.is_symlink()
        target_is_directory = target.is_dir() and not target.is_symlink()
        if source_is_directory:
            if target.is_symlink() or (target.exists() and not target_is_directory):
                target.unlink()
            target.mkdir(exist_ok=True)
            _restore_tree(source, target, ignored)
            shutil.copystat(source, target)
        else:
            if target.exists() or target.is_symlink():
                _remove_tracked(target, ignored)
            shutil.copy2(source, target, follow_symlinks=False)


def restore_checkpoint(target=None, root_dir=None):
    root_path = Path(root_dir or os.getcwd()).resolve()
    with _project_lock(root_path):
        history = get_history(root_path)
        config = load_config(root_path)
        if not history:
            raise ValueError("No checkpoints found. Save one first with 'recovery save'.")
        target = "1" if target is None else str(target).strip() or "1"
        selected = None
        if target.isdigit() or target.startswith("HEAD~"):
            step = int(target[5:] if target.startswith("HEAD~") else target)
            if not 1 <= step <= len(history):
                raise ValueError(f"Checkpoint step {step} is out of range (1-{len(history)}).")
            selected = history[step - 1]
        else:
            selected = next(
                (checkpoint for checkpoint in history
                 if checkpoint["id"] == target or checkpoint["label"].lower() == target.lower()),
                None,
            )
        if selected is None:
            raise ValueError(f"No checkpoint found matching '{target}'.")
        snapshot_dir = _snapshot_root(root_path) / selected["id"]
        if snapshot_dir.is_symlink() or not snapshot_dir.is_dir():
            raise ValueError(f"Snapshot directory for {selected['id']} is missing or unsafe.")
        ignored = config["ignored_patterns"]
        _check_restore_conflicts(snapshot_dir, root_path, ignored)
        # Delay pruning until restoration finishes, keeping its source and safety copy.
        backup = _save_checkpoint(
            f"Auto: Pre-restore safety backup before restoring to '{selected['label']}'",
            "auto", "pre_restore_safety", root_path, prune=False,
        )
        try:
            _restore_tree(snapshot_dir, root_path, ignored)
        except Exception as error:
            raise RuntimeError(
                f"Restore incomplete. Safety backup {backup['id']} is retained. {error}"
            ) from error
        _prune_history(get_history(root_path), root_path, config["max_checkpoints"])
        return dict(selected, safety_backup_id=backup["id"])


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
    print("  [A] Automatic - Requests checkpoints through the assistant integration.")
    print("  [M] Manual - Checkpoints are only created when you or the AI explicitly request them.")
    choice_mode = input("Select mode [A/M] (default: A): ").strip().upper()
    if choice_mode == "M":
        config["mode"] = "manual"
        config["auto_before_edits"] = False
    else:
        config["mode"] = "auto"
        config["auto_before_edits"] = True
        
    print("Automatic saves depend on assistant integration. Periodic scheduling is unavailable.")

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
    print(f"✓ Mode: {config['mode'].upper()} (Agent-guided checkpoints: {config['auto_before_edits']})")
    print("✓ Ready! Use 'recovery save' or 'recovery restore' anytime.\n")
    return config
