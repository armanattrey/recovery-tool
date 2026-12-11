import os
import json
from pathlib import Path

DEFAULT_CONFIG = {
    "version": "1.0.0",
    "mode": "auto",  # "auto" or "manual"
    "auto_before_edits": True,
    "periodic_enabled": False,
    "periodic_interval_seconds": 300,  # 5 minutes
    "max_checkpoints": 50,
    "ignored_patterns": [
        ".git",
        ".recovery",
        "node_modules",
        "__pycache__",
        ".DS_Store",
        ".venv",
        "venv",
        "env",
        ".env",
        "dist",
        "build",
        ".next",
        ".turbo",
        ".cache",
        "*.pyc"
    ]
}

def get_recovery_dir(root_dir=None):
    if root_dir is None:
        root_dir = os.getcwd()
    rec_dir = Path(root_dir) / ".recovery"
    rec_dir.mkdir(parents=True, exist_ok=True)
    return rec_dir

def get_config_path(root_dir=None):
    return get_recovery_dir(root_dir) / "config.json"

def load_config(root_dir=None):
    config = dict(DEFAULT_CONFIG)
    paths = [Path.home() / ".recovery" / "config.json", get_config_path(root_dir)]
    for config_file in paths:
        if config_file.exists():
            try:
                with open(config_file, "r", encoding="utf-8") as f:
                    saved = json.load(f)
                if isinstance(saved, dict):
                    config.update(saved)
            except (OSError, ValueError):
                pass
    return config

def save_config(config, root_dir=None):
    config_file = get_config_path(root_dir)
    with open(config_file, "w", encoding="utf-8") as f:
        json.dump(config, f, indent=2)
    return config
