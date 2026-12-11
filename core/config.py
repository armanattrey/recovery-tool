import os
import json
import tempfile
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
    if rec_dir.is_symlink():
        raise ValueError("Recovery storage must not be a symbolic link.")
    rec_dir.mkdir(parents=True, exist_ok=True)
    return rec_dir

def get_config_path(root_dir=None):
    return get_recovery_dir(root_dir) / "config.json"

def validate_config(config):
    if not isinstance(config, dict):
        raise ValueError("Recovery configuration must be a JSON object.")
    validated = dict(DEFAULT_CONFIG)
    validated.update(config)
    if validated["mode"] not in ("auto", "manual"):
        raise ValueError("Recovery mode must be auto or manual.")
    for key in ("auto_before_edits", "periodic_enabled"):
        if not isinstance(validated[key], bool):
            raise ValueError(f"{key} must be true or false.")
    for key in ("max_checkpoints", "periodic_interval_seconds"):
        if type(validated[key]) is not int or validated[key] < 1:
            raise ValueError(f"{key} must be a positive integer.")
    patterns = validated["ignored_patterns"]
    if not isinstance(patterns, list) or not all(isinstance(item, str) for item in patterns):
        raise ValueError("ignored_patterns must be a list of strings.")
    # Storage and Git metadata must survive even a custom empty ignore list.
    validated["ignored_patterns"] = list(dict.fromkeys(patterns + [".recovery", ".git"]))
    return validated


def write_json(path, data):
    path = Path(path)
    if path.is_symlink():
        raise ValueError(f"Recovery metadata must not be a symbolic link: {path}")
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent,
                                         prefix=".recovery-", delete=False) as handle:
            temporary = Path(handle.name)
            json.dump(data, handle, indent=2)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        temporary.replace(path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def load_config(root_dir=None):
    config = dict(DEFAULT_CONFIG)
    paths = [Path.home() / ".recovery" / "config.json", get_config_path(root_dir)]
    for config_file in dict.fromkeys(paths):
        if config_file.is_symlink():
            raise ValueError(f"Recovery configuration must not be a symbolic link: {config_file}")
        if config_file.exists():
            try:
                with open(config_file, "r", encoding="utf-8") as handle:
                    saved = json.load(handle)
            except (OSError, ValueError) as error:
                raise ValueError(f"Cannot read recovery configuration {config_file}: {error}") from error
            # Validate each layer so a bad global setting cannot pass unnoticed.
            validate_config(saved)
            config.update(saved)
    return validate_config(config)


def save_config(config, root_dir=None):
    config = validate_config(config)
    write_json(get_config_path(root_dir), config)
    return config
