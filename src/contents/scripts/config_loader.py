#!/usr/bin/env python3

"""Persistent widget configuration loader and validator (config.json)."""

from pathlib import Path
from typing import Any

from logger import log
from utils.blacklist import normalize_excluded_extensions
from utils.storage import (
    normalize_local_path,
    read_json_file,
    widget_config_dir,
    write_json_atomic,
)

MAX_ITEMS_LIMIT = 500
MAX_PAGE_SIZE_LIMIT = 200
MAX_SHORTCUT_LENGTH = 40

DEFAULT_SHORTCUTS: dict[str, str] = {
    "focus_search": "Ctrl+F",
    "refresh": "F5",
    "preview": "Space",
    "copy_path": "Ctrl+Shift+C",
    "copy_content": "Ctrl+Alt+C",
    "edit_note": "Ctrl+E",
    "toggle_favorite": "Ctrl+D",
    "unpin_selected": "Delete",
    "next_tab": "Ctrl+Tab",
    "prev_tab": "Ctrl+Shift+Tab",
}

DEFAULT_CONFIG: dict[str, Any] = {
    "max_items": 50,
    "page_size": 16,
    "show_missing_files": False,
    "vscode_db_path": "",
    "excluded_directories": [],
    "excluded_extensions": [],
    "hidden_items": [],
    "show_vscode_tab": True,
    "show_files_tab": True,
    "show_directories_tab": True,
    "show_most_used_tab": True,
    "show_pinned_tab": True,
    "terminal": "",
    "terminal_editor": "",
    "preview_shortcut": DEFAULT_SHORTCUTS["preview"],
    "shortcuts": dict(DEFAULT_SHORTCUTS),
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


def _normalize_hidden_items(raw_hidden: Any) -> list[str]:
    if not isinstance(raw_hidden, list):
        return []
    seen: set[str] = set()
    normalized: list[str] = []
    for entry in raw_hidden:
        if not isinstance(entry, str) or not entry.strip():
            continue
        item_path = normalize_local_path(entry.strip())
        if item_path and item_path not in seen:
            seen.add(item_path)
            normalized.append(item_path)
    return normalized


def _validate_shortcuts(
    raw_shortcuts: Any, legacy_preview: Any
) -> dict[str, str]:
    validated = dict(DEFAULT_SHORTCUTS)
    if isinstance(legacy_preview, str):
        cleaned_legacy = legacy_preview.strip()
        if 0 < len(cleaned_legacy) <= MAX_SHORTCUT_LENGTH:
            validated["preview"] = cleaned_legacy

    if isinstance(raw_shortcuts, dict):
        for key in DEFAULT_SHORTCUTS:
            raw_seq = raw_shortcuts.get(key)
            if isinstance(raw_seq, str):
                cleaned = raw_seq.strip()
                if 0 < len(cleaned) <= MAX_SHORTCUT_LENGTH:
                    validated[key] = cleaned
    return validated


def validate_config(raw: dict[str, Any]) -> dict[str, Any]:
    """Validate and normalize a raw configuration dictionary."""
    validated = DEFAULT_CONFIG.copy()
    validated["excluded_directories"] = []
    validated["excluded_extensions"] = []
    validated["hidden_items"] = []
    validated["shortcuts"] = dict(DEFAULT_SHORTCUTS)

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

    shortcuts = _validate_shortcuts(
        raw.get("shortcuts"), raw.get("preview_shortcut")
    )
    validated["shortcuts"] = shortcuts
    validated["preview_shortcut"] = shortcuts["preview"]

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
    validated["hidden_items"] = _normalize_hidden_items(
        raw.get("hidden_items")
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
    current_shortcuts = dict(current.get("shortcuts", DEFAULT_SHORTCUTS))
    raw_shortcuts = updates.get("shortcuts")
    if isinstance(raw_shortcuts, dict):
        merged["shortcuts"] = {**current_shortcuts, **raw_shortcuts}
        if "preview" in raw_shortcuts:
            merged["preview_shortcut"] = raw_shortcuts["preview"]
    elif "preview_shortcut" in updates and isinstance(
        updates["preview_shortcut"], str
    ):
        merged["shortcuts"] = {
            **current_shortcuts,
            "preview": updates["preview_shortcut"],
        }

    validated = validate_config(merged)
    path = config_path()

    if not write_json_atomic(path, validated):
        raise OSError(f"Could not save config.json at '{path}'")

    return validated


def hide_item(path: str) -> dict[str, Any]:
    """Add an exact local path to hidden_items in config.json."""
    if not isinstance(path, str) or not path.strip():
        return {"ok": False, "error": "No path provided."}

    normalized = normalize_local_path(path.strip())
    current = load_config()
    hidden = list(current.get("hidden_items", []))
    already_hidden = normalized in hidden
    if not already_hidden:
        hidden.append(normalized)

    try:
        updated = save_config({"hidden_items": hidden})
    except OSError as exc:
        return {"ok": False, "error": str(exc)}

    return {
        "ok": True,
        "path": normalized,
        "hidden": True,
        "added": not already_hidden,
        "hidden_items": updated["hidden_items"],
    }


def unhide_item(path: str) -> dict[str, Any]:
    """Remove a local path from hidden_items in config.json."""
    if not isinstance(path, str) or not path.strip():
        return {"ok": False, "error": "No path provided."}

    normalized = normalize_local_path(path.strip())
    current = load_config()
    hidden = list(current.get("hidden_items", []))
    was_hidden = normalized in hidden
    if was_hidden:
        hidden = [entry for entry in hidden if entry != normalized]

    try:
        updated = save_config({"hidden_items": hidden})
    except OSError as exc:
        return {"ok": False, "error": str(exc)}

    return {
        "ok": True,
        "path": normalized,
        "hidden": False,
        "removed": was_hidden,
        "hidden_items": updated["hidden_items"],
    }


# Ensure config.json exists on disk with validated defaults.
def ensure_config() -> Path:
    path = config_path()
    if not path.exists() or path.stat().st_size == 0:
        save_config({})
    return path
