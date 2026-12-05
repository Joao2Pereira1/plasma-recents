#!/usr/bin/env python3

"""Widget-owned persistent history: favorites, app usage, and frecency."""

import json
import math
import os
from pathlib import Path
import time
from typing import Any

from logger import log

MAX_ACCESS_TIMESTAMPS = 50
DEFAULT_HALF_LIFE_DAYS = 7.0


def _xdg_config_home() -> Path:
    raw = os.environ.get("XDG_CONFIG_HOME") or "~/.config"
    return Path(raw).expanduser()


# Return the path to history.json, creating its parent directory if needed.
def history_path() -> Path:
    config_dir = _xdg_config_home() / "recents-tracker-widget"
    config_dir.mkdir(parents=True, exist_ok=True)
    return config_dir / "history.json"


def pinned_files_path() -> Path:
    """Return the path to the widget-owned pinned-files list."""
    config_dir = _xdg_config_home() / "recents-tracker-widget"
    config_dir.mkdir(parents=True, exist_ok=True)
    return config_dir / "pinned.json"


def _empty_history() -> dict[str, Any]:
    return {
        "app_usage": {},
        "favorites": [],
        "frecency": {},
    }


def _normalize_path(path: str) -> str:
    try:
        return str(Path(path).expanduser().resolve(strict=False))
    except (OSError, RuntimeError):
        return os.path.abspath(os.path.normpath(os.path.expanduser(path)))


def load_history() -> dict[str, Any]:
    """Load history.json safely without deleting corrupted files."""
    path = history_path()
    if not path.exists() or path.stat().st_size == 0:
        return _empty_history()

    try:
        with open(path, "r", encoding="utf-8") as handle:
            data = json.load(handle)
    except (OSError, json.JSONDecodeError) as exc:
        log.warning(f"Failed to load history.json '{path}': {exc}")
        return _empty_history()

    if not isinstance(data, dict):
        log.warning(f"Invalid history.json structure in '{path}'.")
        return _empty_history()

    app_usage = data.get("app_usage")
    favorites = data.get("favorites")
    frecency = data.get("frecency")

    return {
        "app_usage": app_usage if isinstance(app_usage, dict) else {},
        "favorites": (
            [p for p in favorites if isinstance(p, str) and p.strip()]
            if isinstance(favorites, list)
            else []
        ),
        "frecency": frecency if isinstance(frecency, dict) else {},
    }


def save_history(history: dict[str, Any]) -> None:
    """Persist history dictionary to history.json."""
    path = history_path()
    try:
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(history, handle, indent=4, ensure_ascii=False)
    except OSError as exc:
        log.error(f"Failed to write history.json '{path}': {exc}")


def toggle_favorite(path: str) -> dict[str, Any]:
    """Toggle a path in the favorites list and persist history.json."""
    if not isinstance(path, str) or not path.strip():
        return {"ok": False, "error": "No path provided."}

    normalized = _normalize_path(path)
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


def load_pinned_files() -> list[str]:
    """Load pinned paths, preserving their order and missing entries."""
    return [entry["path"] for entry in _load_pinned_items()]


def _load_pinned_items() -> list[dict[str, str]]:
    """Load pinned paths from both legacy string lists and typed entries."""
    path = pinned_files_path()
    if not path.exists() or path.stat().st_size == 0:
        return []

    try:
        with open(path, "r", encoding="utf-8") as handle:
            data = json.load(handle)
    except (OSError, json.JSONDecodeError) as exc:
        log.warning(f"Failed to load pinned files '{path}': {exc}")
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
        normalized = _normalize_path(raw_path)
        if normalized not in seen:
            target = Path(normalized)
            kind = raw_kind if raw_kind in ("file", "folder") else (
                "folder" if target.is_dir() else "file"
            )
            pinned.append({"path": normalized, "kind": kind})
            seen.add(normalized)
    return pinned


def save_pinned_files(paths: list[str]) -> bool:
    """Persist paths using the legacy format for compatibility."""
    path = pinned_files_path()
    try:
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(paths, handle, indent=4, ensure_ascii=False)
    except OSError as exc:
        log.error(f"Failed to write pinned files '{path}': {exc}")
        return False
    return True


def _save_pinned_items(items: list[dict[str, str]]) -> bool:
    """Persist typed pinned entries and report whether the write succeeded."""
    path = pinned_files_path()
    try:
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(items, handle, indent=4, ensure_ascii=False)
    except OSError as exc:
        log.error(f"Failed to write pinned files '{path}': {exc}")
        return False
    return True


def list_pinned_items() -> list[dict[str, Any]]:
    """Return pinned files and folders in order, including missing paths."""
    items: list[dict[str, Any]] = []
    for pinned_entry in _load_pinned_items():
        pinned_path = pinned_entry["path"]
        target = Path(pinned_path)
        kind = pinned_entry["kind"]
        exists = target.is_file() if kind == "file" else target.is_dir()
        items.append(
            {
                "name": target.name or pinned_path,
                "path": pinned_path,
                "url": target.as_uri(),
                "kind": kind,
                "exists": exists,
                "favorite": False,
                "timestamp": 0,
            }
        )
    return items


def add_pinned_file(path: str) -> dict[str, Any]:
    """Add an existing local file or folder to the independent pinned list."""
    if not isinstance(path, str) or not path.strip():
        return {"ok": False, "error": "No file or folder path provided."}

    normalized = _normalize_path(path)
    target = Path(normalized)
    if not target.is_file() and not target.is_dir():
        return {"ok": False, "error": "Only existing files or folders can be pinned."}

    pinned = _load_pinned_items()
    if any(entry["path"] == normalized for entry in pinned):
        return {
            "ok": True,
            "path": normalized,
            "added": False,
            "pinned": list_pinned_items(),
        }

    pinned.append({"path": normalized, "kind": "folder" if target.is_dir() else "file"})
    if not _save_pinned_items(pinned):
        return {"ok": False, "error": "Could not save pinned files."}
    return {
        "ok": True,
        "path": normalized,
        "added": True,
        "pinned": list_pinned_items(),
    }


def remove_pinned_file(path: str) -> dict[str, Any]:
    """Remove a pinned path, even if its file no longer exists."""
    if not isinstance(path, str) or not path.strip():
        return {"ok": False, "error": "No file path provided."}

    normalized = _normalize_path(path)
    pinned = _load_pinned_items()
    if not any(entry["path"] == normalized for entry in pinned):
        return {
            "ok": True,
            "path": normalized,
            "removed": False,
            "pinned": list_pinned_items(),
        }

    pinned = [entry for entry in pinned if entry["path"] != normalized]
    if not _save_pinned_items(pinned):
        return {"ok": False, "error": "Could not save pinned files."}
    return {
        "ok": True,
        "path": normalized,
        "removed": True,
        "pinned": list_pinned_items(),
    }


def reorder_pinned_files(paths: Any) -> dict[str, Any]:
    """Persist a complete, duplicate-free ordering of pinned file paths."""
    if not isinstance(paths, list) or not all(
        isinstance(entry, str) and entry.strip() for entry in paths
    ):
        return {"ok": False, "error": "Pinned order must be a list of paths."}

    normalized = [_normalize_path(entry) for entry in paths]
    current = _load_pinned_items()
    current_paths = [entry["path"] for entry in current]
    has_duplicates = len(set(normalized)) != len(normalized)
    if has_duplicates or set(normalized) != set(current_paths):
        return {"ok": False, "error": "Pinned order does not match the list."}

    kinds = {entry["path"]: entry["kind"] for entry in current}
    reordered = [{"path": path, "kind": kinds[path]} for path in normalized]
    if not _save_pinned_items(reordered):
        return {"ok": False, "error": "Could not save pinned files."}
    return {
        "ok": True,
        "paths": normalized,
        "pinned": list_pinned_items(),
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

    normalized = _normalize_path(path)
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
        item_path = _normalize_path(str(item_copy.get("path", "")))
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
            norm_path = _normalize_path(str(item.get("path", "")))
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
