#!/usr/bin/env python3

"""Persistent curated Pinned list (pinned.json) for local files and folders."""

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
        else:
            raw_path = entry
            raw_kind = None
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
        pinned.append({"path": normalized, "kind": kind})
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
    pinned.append({"path": normalized, "kind": kind})
    if not write_json_atomic(pinned_files_path(), pinned):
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

    remaining = [entry for entry in pinned if entry["path"] != normalized]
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
    current_paths = [entry["path"] for entry in current]
    has_duplicates = len(set(normalized)) != len(normalized)
    if has_duplicates or set(normalized) != set(current_paths):
        return {
            "ok": False,
            "error": "Pinned order does not match the list.",
        }

    kinds = {entry["path"]: entry["kind"] for entry in current}
    reordered = [{"path": item, "kind": kinds[item]} for item in normalized]
    if not write_json_atomic(pinned_files_path(), reordered):
        return {"ok": False, "error": "Could not save pinned files."}
    return {
        "ok": True,
        "paths": normalized,
        "pinned": list_pinned_items(),
    }
