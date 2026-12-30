#!/usr/bin/env python3

"""Persistent widget configuration loader and validator (config.json)."""

from pathlib import Path
from typing import Any

from logger import log
from utils.blacklist import normalize_excluded_extensions
from utils.storage import (
    read_json_file,
    widget_config_dir,
    write_json_atomic,
)

MAX_ITEMS_LIMIT = 500
MAX_PAGE_SIZE_LIMIT = 200

DEFAULT_CONFIG: dict[str, Any] = {
    "max_items": 50,
    "page_size": 16,
    "show_missing_files": False,
    "vscode_db_path": "",
    "excluded_directories": [],
    "excluded_extensions": [],
    "show_vscode_tab": True,
    "show_files_tab": True,
    "show_directories_tab": True,
    "show_most_used_tab": True,
    "show_pinned_tab": True,
    "terminal": "",
    "terminal_editor": "",
    "preview_shortcut": "Space",
    "colored_badges": False,
    "refresh_interval": 0,
}


# Return the Path to config.json, creating its parent directory if needed.
def config_path() -> Path:
    return widget_config_dir() / "config.json"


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
    validated["excluded_extensions"] = []

    if _is_positive_int(raw.get("max_items")):
        validated["max_items"] = min(raw["max_items"], MAX_ITEMS_LIMIT)

    if _is_positive_int(raw.get("page_size")):
        validated["page_size"] = min(raw["page_size"], MAX_PAGE_SIZE_LIMIT)

    if _is_non_negative_int(raw.get("refresh_interval")):
        validated["refresh_interval"] = raw["refresh_interval"]

    for bool_key in (
        "show_missing_files",
        "show_vscode_tab",
        "show_files_tab",
        "show_directories_tab",
        "show_most_used_tab",
        "show_pinned_tab",
        "colored_badges",
    ):
        if isinstance(raw.get(bool_key), bool):
            validated[bool_key] = raw[bool_key]

    for str_key in ("vscode_db_path", "terminal", "terminal_editor"):
        val = raw.get(str_key)
        if isinstance(val, str):
            validated[str_key] = val.strip()

    raw_shortcut = raw.get("preview_shortcut")
    if isinstance(raw_shortcut, str) and raw_shortcut.strip():
        validated["preview_shortcut"] = raw_shortcut.strip()

    excluded = raw.get("excluded_directories")
    if isinstance(excluded, list):
        validated["excluded_directories"] = [
            entry.strip()
            for entry in excluded
            if isinstance(entry, str) and entry.strip()
        ]

    validated["excluded_extensions"] = normalize_excluded_extensions(
        raw.get("excluded_extensions")
    )

    return validated


def load_config() -> dict[str, Any]:
    """Load config.json from disk, falling back safely to defaults."""
    path = config_path()
    user_config, ok = read_json_file(path)
    if not ok:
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

    if not write_json_atomic(path, validated):
        raise OSError(f"Could not save config.json at '{path}'")

    return validated


# Ensure config.json exists on disk with validated defaults.
def ensure_config() -> Path:
    path = config_path()
    if not path.exists() or path.stat().st_size == 0:
        save_config({})
    return path
