#!/usr/bin/env python3

"""Persistent curated Pinned list (pinned.json) for local files and folders."""

from datetime import date
from pathlib import Path
from typing import Any

from logger import log
from utils.git_info import detect_git_branch
from utils.storage import (
    normalize_local_path,
    read_json_file,
    widget_config_dir,
    write_json_atomic,
)


# Return the path to pinned.json, creating its parent directory if needed.
def pinned_files_path() -> Path:
    return widget_config_dir() / "pinned.json"


def _validate_due_date(raw_due: Any) -> tuple[str, str | None]:
    if raw_due is None:
        return "", None
    if not isinstance(raw_due, str):
        return "", "Invalid due date format (expected YYYY-MM-DD)."
    cleaned = raw_due.strip()
    if not cleaned:
        return "", None
    try:
        parsed = date.fromisoformat(cleaned)
    except ValueError:
        return "", "Invalid due date format (expected YYYY-MM-DD)."
    return parsed.isoformat(), None


def _serialize_entry(entry: dict[str, str]) -> dict[str, str]:
    payload: dict[str, str] = {
        "path": entry["path"],
        "kind": entry["kind"],
    }
    if entry.get("note"):
        payload["note"] = entry["note"]
    if entry.get("due_date"):
        payload["due_date"] = entry["due_date"]
    return payload


def _load_pinned_items() -> list[dict[str, str]]:
    """Load pinned entries from legacy string lists and typed dicts."""
    path = pinned_files_path()
    data, ok = read_json_file(path)
    if not ok:
        return []

    if not isinstance(data, list):
        log.warning(f"Invalid pinned files structure in '{path}'.")
        return []

    pinned: list[dict[str, str]] = []
    seen: set[str] = set()
    for entry in data:
        if isinstance(entry, dict):
            raw_path = entry.get("path")
            raw_kind = entry.get("kind")
            raw_note = entry.get("note", "")
            raw_due = entry.get("due_date", "")
        else:
            raw_path = entry
            raw_kind = None
            raw_note = ""
            raw_due = ""
        if not isinstance(raw_path, str) or not raw_path.strip():
            continue
        normalized = normalize_local_path(raw_path)
        if normalized in seen:
            continue
        target = Path(normalized)
        kind = (
            raw_kind
            if raw_kind in ("file", "folder")
            else ("folder" if target.is_dir() else "file")
        )
        note = raw_note.strip() if isinstance(raw_note, str) else ""
        due_date, due_err = _validate_due_date(raw_due)
        if due_err:
            due_date = ""
        pinned.append(
            {
                "path": normalized,
                "kind": kind,
                "note": note,
                "due_date": due_date,
            }
        )
        seen.add(normalized)
    return pinned


# Return pinned paths in saved order, preserving missing entries.
def load_pinned_files() -> list[str]:
    return [entry["path"] for entry in _load_pinned_items()]


def list_pinned_items() -> list[dict[str, Any]]:
    """Return pinned files and folders in order, including missing paths."""
    items: list[dict[str, Any]] = []
    for pinned_entry in _load_pinned_items():
        pinned_path = pinned_entry["path"]
        target = Path(pinned_path)
        kind = pinned_entry["kind"]
        exists = target.is_file() if kind == "file" else target.is_dir()
        is_git, git_branch = (
            detect_git_branch(pinned_path)
            if kind == "folder" and exists
            else (False, "")
        )
        items.append(
            {
                "name": target.name or pinned_path,
                "path": pinned_path,
                "url": target.as_uri(),
                "kind": kind,
                "exists": exists,
                "favorite": False,
                "timestamp": 0,
                "is_git": is_git,
                "git_branch": git_branch,
                "note": pinned_entry.get("note", ""),
                "due_date": pinned_entry.get("due_date", ""),
            }
        )
    return items


def add_pinned_file(path: str) -> dict[str, Any]:
    """Add an existing local file or folder to the independent pinned list."""
    if not isinstance(path, str) or not path.strip():
        return {"ok": False, "error": "No file or folder path provided."}

    normalized = normalize_local_path(path)
    target = Path(normalized)
    if not target.is_file() and not target.is_dir():
        return {
            "ok": False,
            "error": "Only existing files or folders can be pinned.",
        }

    pinned = _load_pinned_items()
    if any(entry["path"] == normalized for entry in pinned):
        return {
            "ok": True,
            "path": normalized,
            "added": False,
            "pinned": list_pinned_items(),
        }

    kind = "folder" if target.is_dir() else "file"
    pinned.append(
        {"path": normalized, "kind": kind, "note": "", "due_date": ""}
    )
    serialized = [_serialize_entry(entry) for entry in pinned]
    if not write_json_atomic(pinned_files_path(), serialized):
        return {"ok": False, "error": "Could not save pinned files."}
    return {
        "ok": True,
        "path": normalized,
        "added": True,
        "pinned": list_pinned_items(),
    }


def remove_pinned_file(path: str) -> dict[str, Any]:
    """Remove a pinned path, even if its target no longer exists."""
    if not isinstance(path, str) or not path.strip():
        return {"ok": False, "error": "No file path provided."}

    normalized = normalize_local_path(path)
    pinned = _load_pinned_items()
    if not any(entry["path"] == normalized for entry in pinned):
        return {
            "ok": True,
            "path": normalized,
            "removed": False,
            "pinned": list_pinned_items(),
        }

    remaining = [
        _serialize_entry(entry)
        for entry in pinned
        if entry["path"] != normalized
    ]
    if not write_json_atomic(pinned_files_path(), remaining):
        return {"ok": False, "error": "Could not save pinned files."}
    return {
        "ok": True,
        "path": normalized,
        "removed": True,
        "pinned": list_pinned_items(),
    }


def reorder_pinned_files(paths: Any) -> dict[str, Any]:
    """Persist a complete, duplicate-free ordering of pinned paths."""
    if not isinstance(paths, list) or not all(
        isinstance(entry, str) and entry.strip() for entry in paths
    ):
        return {
            "ok": False,
            "error": "Pinned order must be a list of paths.",
        }

    normalized = [normalize_local_path(entry) for entry in paths]
    current = _load_pinned_items()
    current_by_path = {entry["path"]: entry for entry in current}
    has_duplicates = len(set(normalized)) != len(normalized)
    if has_duplicates or set(normalized) != set(current_by_path):
        return {
            "ok": False,
            "error": "Pinned order does not match the list.",
        }

    reordered = [
        _serialize_entry(current_by_path[item]) for item in normalized
    ]
    if not write_json_atomic(pinned_files_path(), reordered):
        return {"ok": False, "error": "Could not save pinned files."}
    return {
        "ok": True,
        "paths": normalized,
        "pinned": list_pinned_items(),
    }


def update_pinned_meta(
    path: str,
    note: str | None = None,
    due_date: str | None = None,
) -> dict[str, Any]:
    """Update optional note and due_date metadata for a pinned item."""
    if not isinstance(path, str) or not path.strip():
        return {"ok": False, "error": "No path provided."}

    normalized = normalize_local_path(path)
    pinned = _load_pinned_items()
    target_entry: dict[str, str] | None = None
    for entry in pinned:
        if entry["path"] == normalized:
            target_entry = entry
            break

    if target_entry is None:
        return {"ok": False, "error": "Item is not in Pinned."}

    if due_date is not None:
        validated_due, err = _validate_due_date(due_date)
        if err:
            return {"ok": False, "error": err}
        target_entry["due_date"] = validated_due

    if note is not None:
        target_entry["note"] = note.strip() if isinstance(note, str) else ""

    serialized = [_serialize_entry(entry) for entry in pinned]
    if not write_json_atomic(pinned_files_path(), serialized):
        return {"ok": False, "error": "Could not save pinned metadata."}

    return {
        "ok": True,
        "path": normalized,
        "note": target_entry["note"],
        "due_date": target_entry["due_date"],
        "pinned": list_pinned_items(),
    }
