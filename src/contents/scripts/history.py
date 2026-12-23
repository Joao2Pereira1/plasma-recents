#!/usr/bin/env python3

"""Widget-owned persistent history: favorites, app usage, and frecency."""

from datetime import date
import math
import os
from pathlib import Path
import time
from typing import Any

from logger import log
from utils.storage import (
    normalize_local_path,
    read_json_file,
    widget_config_dir,
    write_json_atomic,
)

MAX_ACCESS_TIMESTAMPS = 50
DEFAULT_HALF_LIFE_DAYS = 7.0


# Return the path to history.json, creating its parent directory if needed.
def history_path() -> Path:
    return widget_config_dir() / "history.json"


def _empty_history() -> dict[str, Any]:
    return {
        "app_usage": {},
        "favorites": [],
        "frecency": {},
        "aliases": {},
        "notes": {},
    }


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


def load_history() -> dict[str, Any]:
    """Load history.json safely without deleting corrupted files."""
    path = history_path()
    data, ok = read_json_file(path)
    if not ok:
        return _empty_history()

    if not isinstance(data, dict):
        log.warning(f"Invalid history.json structure in '{path}'.")
        return _empty_history()

    app_usage = data.get("app_usage")
    favorites = data.get("favorites")
    frecency = data.get("frecency")
    raw_aliases = data.get("aliases")
    aliases: dict[str, str] = {}
    if isinstance(raw_aliases, dict):
        for raw_path, raw_alias in raw_aliases.items():
            if (
                isinstance(raw_path, str)
                and raw_path.strip()
                and isinstance(raw_alias, str)
                and raw_alias.strip()
            ):
                aliases[normalize_local_path(raw_path)] = raw_alias.strip()

    raw_notes = data.get("notes")
    notes: dict[str, dict[str, str]] = {}
    if isinstance(raw_notes, dict):
        for raw_path, raw_meta in raw_notes.items():
            if (
                not isinstance(raw_path, str)
                or not raw_path.strip()
                or not isinstance(raw_meta, dict)
            ):
                continue
            raw_note = raw_meta.get("note", "")
            note_text = raw_note.strip() if isinstance(raw_note, str) else ""
            due_date, due_err = _validate_due_date(
                raw_meta.get("due_date", "")
            )
            if due_err:
                due_date = ""
            if note_text or due_date:
                notes[normalize_local_path(raw_path)] = {
                    "note": note_text,
                    "due_date": due_date,
                }

    return {
        "app_usage": app_usage if isinstance(app_usage, dict) else {},
        "favorites": (
            [p for p in favorites if isinstance(p, str) and p.strip()]
            if isinstance(favorites, list)
            else []
        ),
        "frecency": frecency if isinstance(frecency, dict) else {},
        "aliases": aliases,
        "notes": notes,
    }


# Persist history dictionary atomically to history.json.
def save_history(history: dict[str, Any]) -> None:
    write_json_atomic(history_path(), history)


def toggle_favorite(path: str) -> dict[str, Any]:
    """Toggle a path in the favorites list and persist history.json."""
    if not isinstance(path, str) or not path.strip():
        return {"ok": False, "error": "No path provided."}

    normalized = normalize_local_path(path)
    history = load_history()
    favorites = list(history["favorites"])

    if normalized in favorites:
        favorites.remove(normalized)
        is_fav = False
    else:
        favorites.insert(0, normalized)
        is_fav = True

    history["favorites"] = favorites
    save_history(history)
    return {
        "ok": True,
        "path": normalized,
        "favorite": is_fav,
        "favorites": favorites,
    }


def item_type_key(path: str) -> str:
    """Return the usage bucket key ('directory' or lowercase extension)."""
    target = Path(path).expanduser()
    if target.is_dir():
        return "directory"
    suffix = target.suffix.lower()
    return suffix if suffix else "no_ext"


def record_app_usage(path: str, app_identifier: str) -> None:
    """Increment app usage counter and record an access timestamp."""
    if not path or not app_identifier:
        return

    normalized = normalize_local_path(path)
    type_key = item_type_key(normalized)
    app_key = app_identifier.strip().lower()
    if not app_key:
        return

    history = load_history()
    app_usage = history["app_usage"]
    bucket = app_usage.get(type_key)
    if not isinstance(bucket, dict):
        bucket = {}
        app_usage[type_key] = bucket

    current_count = bucket.get(app_key, 0)
    bucket[app_key] = (
        int(current_count) + 1 if isinstance(current_count, int) else 1
    )

    frecency = history["frecency"]
    timestamps = frecency.get(normalized)
    if not isinstance(timestamps, list):
        timestamps = []
    timestamps.append(int(time.time()))
    frecency[normalized] = timestamps[-MAX_ACCESS_TIMESTAMPS:]

    save_history(history)


def sort_apps_by_usage(
    apps: list[dict[str, Any]], path: str
) -> list[dict[str, Any]]:
    """Sort applications by recorded usage frequency for the path's type."""
    if not path or not apps:
        return list(apps)

    history = load_history()
    type_key = item_type_key(path)
    bucket = history.get("app_usage", {}).get(type_key, {})
    if not isinstance(bucket, dict) or not bucket:
        return list(apps)

    def usage_score(app: dict[str, Any]) -> int:
        cmd = str(app.get("command", "")).strip().lower()
        name = str(app.get("name", "")).strip().lower()
        exe_name = Path(cmd.split()[0]).name.lower() if cmd else ""
        return max(
            int(bucket.get(cmd, 0) or 0),
            int(bucket.get(name, 0) or 0),
            int(bucket.get(exe_name, 0) or 0),
        )

    return sorted(apps, key=usage_score, reverse=True)


def apply_favorites(
    items: list[dict[str, Any]],
    favorites: list[str],
    expected_kind: str | None = None,
    include_missing: bool = False,
    inject_unlisted: bool = True,
) -> list[dict[str, Any]]:
    """Mark favorite items and place them at the top of the list."""
    fav_set = set(favorites)
    present_paths: set[str] = set()
    fav_items: list[dict[str, Any]] = []
    regular_items: list[dict[str, Any]] = []

    for item in items:
        item_copy = dict(item)
        item_path = normalize_local_path(str(item_copy.get("path", "")))
        present_paths.add(item_path)
        is_fav = item_path in fav_set
        item_copy["favorite"] = is_fav
        if is_fav:
            fav_items.append(item_copy)
        else:
            regular_items.append(item_copy)

    if not inject_unlisted:
        return fav_items + regular_items

    # Preserve favorites that aged out of external history files.
    for fav_path in favorites:
        if fav_path in present_paths:
            continue
        target = Path(fav_path)
        exists = os.path.exists(fav_path)
        if not exists and not include_missing:
            continue
        is_dir = os.path.isdir(fav_path)
        if expected_kind == "folder" and (not exists or not is_dir):
            continue
        if expected_kind == "file" and exists and is_dir:
            continue
        fav_items.append(
            {
                "name": target.name or fav_path,
                "path": fav_path,
                "kind": "folder" if is_dir else "file",
                "exists": exists,
                "favorite": True,
            }
        )

    return fav_items + regular_items


def compute_frecency_score(
    timestamps: list[int],
    now: float | None = None,
    half_life_days: float = DEFAULT_HALF_LIFE_DAYS,
) -> float:
    """Compute an exponentially decayed frecency score from timestamps."""
    if not timestamps:
        return 0.0
    current_time = now if now is not None else time.time()
    decay_seconds = max(1.0, half_life_days * 86400.0 / math.log(2.0))
    total = 0.0
    for ts in timestamps:
        if not isinstance(ts, (int, float)) or ts <= 0:
            continue
        age = max(0.0, current_time - float(ts))
        total += math.exp(-age / decay_seconds)
    return total


def build_most_used_items(
    recent_files: list[dict[str, Any]],
    recent_dirs: list[dict[str, Any]],
    history: dict[str, Any],
    limit: int = 50,
    now: float | None = None,
) -> list[dict[str, Any]]:
    """Rank combined items by frecency using XBEL and history timestamps."""
    frecency_map = history.get("frecency", {})
    fav_set = set(history.get("favorites", []))
    combined: dict[str, dict[str, Any]] = {}

    for default_kind, source_list in (
        ("file", recent_files),
        ("folder", recent_dirs),
    ):
        for item in source_list:
            norm_path = normalize_local_path(str(item.get("path", "")))
            if not norm_path:
                continue
            timestamps: list[int] = []
            raw_hist = frecency_map.get(norm_path)
            if isinstance(raw_hist, list):
                timestamps.extend(
                    int(t) for t in raw_hist if isinstance(t, (int, float))
                )
            xbel_ts = item.get("timestamp")
            if isinstance(xbel_ts, (int, float)) and xbel_ts > 0:
                timestamps.append(int(xbel_ts))

            score = compute_frecency_score(timestamps, now=now)
            if (
                norm_path not in combined
                or score > combined[norm_path]["score"]
            ):
                entry = dict(item)
                entry["kind"] = entry.get("kind", default_kind)
                entry["favorite"] = norm_path in fav_set
                entry["score"] = score
                combined[norm_path] = entry

    ranked = sorted(
        combined.values(),
        key=lambda entry: (
            bool(entry.get("favorite")),
            float(entry.get("score", 0.0)),
            int(entry.get("timestamp", 0) or 0),
        ),
        reverse=True,
    )
    return ranked[:limit]


def set_item_alias(path: str, alias: str) -> dict[str, Any]:
    """Set or clear a custom display alias for a local path in history.json."""
    if not isinstance(path, str) or not path.strip():
        return {"ok": False, "error": "No path provided."}

    normalized = normalize_local_path(path)
    cleaned_alias = alias.strip() if isinstance(alias, str) else ""
    history = load_history()
    aliases = dict(history.get("aliases", {}))

    if cleaned_alias:
        aliases[normalized] = cleaned_alias
    else:
        aliases.pop(normalized, None)

    history["aliases"] = aliases
    save_history(history)
    return {
        "ok": True,
        "path": normalized,
        "alias": cleaned_alias,
        "aliases": aliases,
    }


def apply_aliases(
    items: list[dict[str, Any]],
    aliases: dict[str, str],
) -> list[dict[str, Any]]:
    """Apply user-defined display aliases to items while keeping real names."""
    result: list[dict[str, Any]] = []
    for item in items:
        copy_item = dict(item)
        raw_path = str(copy_item.get("path", ""))
        original_name = str(copy_item.get("name", ""))
        copy_item["original_name"] = original_name
        norm = normalize_local_path(raw_path) if raw_path else ""
        alias = aliases.get(norm, "") if norm else ""
        copy_item["alias"] = alias
        if alias:
            copy_item["name"] = alias
        result.append(copy_item)
    return result


def set_item_note(
    path: str,
    note: str | None = None,
    due_date: str | None = None,
) -> dict[str, Any]:
    """Set or clear a short note and optional due_date for any local path."""
    if not isinstance(path, str) or not path.strip():
        return {"ok": False, "error": "No path provided."}

    normalized = normalize_local_path(path)
    history = load_history()
    notes = dict(history.get("notes", {}))
    existing = notes.get(normalized, {})

    next_note = str(existing.get("note", ""))
    next_due = str(existing.get("due_date", ""))

    if due_date is not None:
        validated_due, err = _validate_due_date(due_date)
        if err:
            return {"ok": False, "error": err}
        next_due = validated_due

    if note is not None:
        next_note = note.strip() if isinstance(note, str) else ""

    if next_note or next_due:
        notes[normalized] = {"note": next_note, "due_date": next_due}
    else:
        notes.pop(normalized, None)

    history["notes"] = notes
    save_history(history)
    return {
        "ok": True,
        "path": normalized,
        "note": next_note,
        "due_date": next_due,
        "notes": notes,
    }


def apply_notes(
    items: list[dict[str, Any]],
    notes: dict[str, dict[str, str]],
) -> list[dict[str, Any]]:
    """Attach persisted note and due_date metadata to item dicts."""
    result: list[dict[str, Any]] = []
    for item in items:
        copy_item = dict(item)
        raw_path = str(copy_item.get("path", ""))
        norm = normalize_local_path(raw_path) if raw_path else ""
        entry = notes.get(norm) if norm else None
        if isinstance(entry, dict):
            copy_item["note"] = str(entry.get("note", ""))
            copy_item["due_date"] = str(entry.get("due_date", ""))
        else:
            copy_item["note"] = str(copy_item.get("note", ""))
            copy_item["due_date"] = str(copy_item.get("due_date", ""))
        result.append(copy_item)
    return result
