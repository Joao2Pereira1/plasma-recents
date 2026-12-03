#!/usr/bin/env python3

"""Persistent widget configuration loader and validator (config.json)."""

import json
import os
from pathlib import Path
from typing import Any

from logger import log

DEFAULT_CONFIG: dict[str, Any] = {
    "max_items": 50,
    "page_size": 16,
    "show_missing_files": False,
    "vscode_db_path": "",
    "excluded_directories": [],
    "show_vscode_tab": True,
    "show_files_tab": True,
    "show_directories_tab": True,
    "show_most_used_tab": True,
    "show_pinned_tab": True,
    "terminal": "",
    "refresh_interval": 0,
}


def _xdg_config_home() -> Path:
    raw = os.environ.get("XDG_CONFIG_HOME") or "~/.config"
    return Path(raw).expanduser()


# Return the Path to config.json, creating its parent directory if needed.
def config_path() -> Path:
    config_dir = _xdg_config_home() / "recents-tracker-widget"
    config_dir.mkdir(parents=True, exist_ok=True)
    return config_dir / "config.json"


def _is_positive_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value > 0


def _is_non_negative_int(value: Any) -> bool:
    return (
        isinstance(value, int) and not isinstance(value, bool) and value >= 0
    )


def validate_config(raw: dict[str, Any]) -> dict[str, Any]:
    """Validate and normalize a raw configuration dictionary."""
    validated = DEFAULT_CONFIG.copy()
    validated["excluded_directories"] = []

    if _is_positive_int(raw.get("max_items")):
        validated["max_items"] = raw["max_items"]

    if _is_positive_int(raw.get("page_size")):
        validated["page_size"] = raw["page_size"]

    if _is_non_negative_int(raw.get("refresh_interval")):
        validated["refresh_interval"] = raw["refresh_interval"]

    for bool_key in (
        "show_missing_files",
        "show_vscode_tab",
        "show_files_tab",
        "show_directories_tab",
        "show_most_used_tab",
        "show_pinned_tab",
    ):
        if isinstance(raw.get(bool_key), bool):
            validated[bool_key] = raw[bool_key]

    for str_key in ("vscode_db_path", "terminal"):
        val = raw.get(str_key)
        if isinstance(val, str):
            validated[str_key] = val.strip()

    excluded = raw.get("excluded_directories")
    if isinstance(excluded, list):
        validated["excluded_directories"] = [
            entry.strip()
            for entry in excluded
            if isinstance(entry, str) and entry.strip()
        ]

    return validated


def load_config() -> dict[str, Any]:
    """Load config.json from disk, falling back safely to defaults."""
    path = config_path()
    if not path.exists() or path.stat().st_size == 0:
        return validate_config({})

    try:
        with open(path, "r", encoding="utf-8") as handle:
            user_config = json.load(handle)
    except (OSError, json.JSONDecodeError) as exc:
        log.warning(f"Failed to load config.json '{path}': {exc}")
        return validate_config({})

    if not isinstance(user_config, dict):
        log.warning(
            f"Invalid config.json structure in '{path}'; using defaults."
        )
        return validate_config({})

    return validate_config(user_config)


def save_config(updates: dict[str, Any]) -> dict[str, Any]:
    """Merge updates into the current config, validate, and write to disk."""
    current = load_config()
    merged = {**current, **updates}
    validated = validate_config(merged)
    path = config_path()

    try:
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(validated, handle, indent=4, ensure_ascii=False)
    except OSError as exc:
        log.error(f"Failed to save config.json '{path}': {exc}")
        raise

    return validated


# Ensure config.json exists on disk with validated defaults.
def ensure_config() -> Path:
    path = config_path()
    if not path.exists() or path.stat().st_size == 0:
        save_config({})
    return path
