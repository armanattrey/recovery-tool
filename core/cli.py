import sys
import argparse
import time
from core.engine import (
    save_checkpoint,
    list_checkpoints,
    restore_checkpoint,
    run_init_wizard,
    format_relative_time
)
from core.config import load_config, save_config

def _main():
    parser = argparse.ArgumentParser(
        prog="recovery",
        description="🛡️  Recovery Tool - Zero-friction checkpoints & rollbacks for AI vibe-coding"
    )
    subparsers = parser.add_subparsers(dest="command", help="Available subcommands")

    # init
    p_init = subparsers.add_parser("init", help="Initialize recovery tool in current project")
    p_init.add_argument("--non-interactive", action="store_true", help="Run without interactive prompts")
    p_init.add_argument("--mode", choices=["auto", "manual"], default="auto", help="Initial tracking mode")

    # save
    p_save = subparsers.add_parser("save", help="Save a new recovery checkpoint")
    p_save.add_argument("label", nargs="?", default=None, help="Descriptive label for this checkpoint")
    p_save.add_argument("--mode", choices=["auto", "manual"], default="manual", help="Mode tag")

    # restore / rollback / undo
    p_restore = subparsers.add_parser("restore", help="Restore project to a prior checkpoint")
    p_restore.add_argument("target", nargs="?", default="1", help="Target step offset (e.g. 1 = 1 step back, 2 = 2 steps back) or checkpoint ID")

    p_rollback = subparsers.add_parser("rollback", help="Step back 1 or N checkpoints (alias for restore)")
    p_rollback.add_argument("steps", nargs="?", default="1", help="Number of steps to roll back (default: 1)")

    # list / history
    p_list = subparsers.add_parser("list", help="List recent recovery checkpoints")
    p_list.add_argument("-n", "--limit", type=int, default=10, help="Number of checkpoints to display")

    # periodic watcher
    p_watch = subparsers.add_parser("watch", help="Save periodic checkpoints while this process runs")
    p_watch.add_argument("--interval", type=int, help="Snapshot interval in seconds")

    # status
    p_status = subparsers.add_parser("status", help="Show recovery tool status and active tracking mode")

    # config
    p_config = subparsers.add_parser("config", help="View or update recovery configuration")
    p_config.add_argument("--mode", choices=["auto", "manual"], help="Set tracking mode (auto / manual)")
    p_config.add_argument("--periodic", choices=["true", "false"], help="Enable or disable periodic checkpoints")
    p_config.add_argument("--interval", type=int, help="Periodic interval in seconds")

    args = parser.parse_args()

    if not args.command or args.command == "status":
        config = load_config()
        history = list_checkpoints(limit=1)
        print("\n🛡️  Recovery Tool Status")
        print("------------------------")
        print(f"Tracking Mode:        {config.get('mode', 'auto').upper()}")
        print(f"Agent checkpoint preference: {config['auto_before_edits']} (requires assistant integration)")
        state = "enabled" if config["periodic_enabled"] else "disabled"
        print(f"Periodic scheduling: {state}")
        print(f"Total Checkpoints:    {len(list_checkpoints(limit=None))}")
        if history:
            latest = history[0]
            print(f"Latest Checkpoint:    {latest['label']} ({format_relative_time(latest['timestamp'])})")
            print(f"Latest ID:            {latest['id']}")
        else:
            print("Latest Checkpoint:    None recorded yet")
        print("")
        return 0

    if args.command == "init":
        if args.non_interactive:
            config = load_config()
            config["mode"] = args.mode
            config["auto_before_edits"] = (args.mode == "auto")
            save_config(config)
            save_checkpoint("Initial baseline checkpoint", mode=args.mode, source="init_cli")
            print(f"✓ Initialized recovery tool in {args.mode.upper()} mode.")
        else:
            run_init_wizard(interactive=True)
        return 0

    if args.command == "save":
        cp = save_checkpoint(label=args.label, mode=args.mode, source="cli")
        print(f"✓ Checkpoint saved: \"{cp['label']}\"")
        print(f"  ID: {cp['id']} | Files tracked: {cp['files_count']} | Mode: {cp['mode'].upper()}")
        return 0

    if args.command in ["restore", "rollback"]:
        target = getattr(args, "target", getattr(args, "steps", "1"))
        try:
            restored = restore_checkpoint(target)
            print(f"🎉 Successfully restored project to: \"{restored['label']}\"")
            print(f"   Checkpoint ID: {restored['id']} ({format_relative_time(restored['timestamp'])})")
            print(f"   Safety backup ID: {restored['safety_backup_id']}")
            return 0
        except Exception as e:
            print(f"❌ Restore failed: {e}", file=sys.stderr)
            return 1

    if args.command == "list":
        cps = list_checkpoints(limit=args.limit)
        if not cps:
            print("No checkpoints found. Run 'recovery save' to create one.")
            return 0
        print("\n📋 Saved Recovery Checkpoints (Newest First):")
        print("--------------------------------------------------------------------------------------")
        print(f"{'STEP':<10} {'TIME':<14} {'MODE':<8} {'LABEL':<35} {'ID'}")
        print("--------------------------------------------------------------------------------------")
        for i, cp in enumerate(cps):
            step_tag = f"[HEAD~{i + 1}]"
            rel_time = format_relative_time(cp['timestamp'])
            mode_tag = cp.get('mode', 'manual')[:6].upper()
            label = (cp['label'][:32] + "...") if len(cp['label']) > 35 else cp['label']
            print(f"{step_tag:<10} {rel_time:<14} {mode_tag:<8} {label:<35} {cp['id']}")
        print("--------------------------------------------------------------------------------------")
        print("💡 Tip: Run 'recovery restore 1' to go back 1 step, or 'recovery restore <ID>'.\n")
        return 0

    if args.command == "watch":
        config = load_config()
        if not config["periodic_enabled"] and args.interval is None:
            parser.error("Enable periodic snapshots with 'recovery config --periodic true' or pass --interval.")
        interval = args.interval if args.interval is not None else config["periodic_interval_seconds"]
        if interval < 30:
            parser.error("Snapshot interval must be at least 30 seconds.")
        print(f"Periodic snapshots every {interval}s. Press Ctrl-C to stop.", flush=True)
        try:
            while True:
                time.sleep(interval)
                checkpoint = save_checkpoint(label="Periodic checkpoint", mode="auto", source="periodic")
                print(f"✓ Periodic checkpoint saved: {checkpoint['id']}", flush=True)
        except KeyboardInterrupt:
            print("Periodic snapshots stopped.", flush=True)
            return 0

    if args.command == "config":
        config = load_config()
        changed = False
        if args.mode:
            config["mode"] = args.mode
            config["auto_before_edits"] = (args.mode == "auto")
            changed = True
        if args.periodic is not None:
            config["periodic_enabled"] = (args.periodic == "true")
            changed = True
        if args.interval is not None:
            if args.interval < 30:
                parser.error("Snapshot interval must be at least 30 seconds.")
            config["periodic_interval_seconds"] = args.interval
            changed = True
        if changed:
            save_config(config)
            print("✓ Recovery configuration updated.")
        print(f"Mode: {config.get('mode')}")
        print(f"Agent checkpoint preference: {config['auto_before_edits']} (requires assistant integration)")
        print(f"Periodic enabled: {config['periodic_enabled']}")
        print("Run recovery watch in a project terminal to start periodic snapshots.")
        print(f"Periodic interval: {config.get('periodic_interval_seconds')}s")
        return 0

def main():
    try:
        return _main()
    except (OSError, ValueError, RuntimeError) as error:
        print(f"Recovery failed: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main() or 0)
