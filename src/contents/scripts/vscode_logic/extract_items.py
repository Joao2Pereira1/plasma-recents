#!/usr/bin/env python3

"""Extracts recent files, folders, and workspaces from VS Code's state DB.

VS Code stores recent items in `state.vscdb` (SQLite) using `ItemTable`
as a key-value store, where `history.recentlyOpenedPathsList` maps to
JSON containing `entries` with `fileUri`, `folderUri`, or
`workspace.configPath`.
"""

import json
from pathlib import Path
import sqlite3
from typing import Any
from urllib.parse import unquote, urlparse

from logger import log
from utils.blacklist import is_extension_excluded, is_path_blacklisted
from utils.storage import (
    choose_preferred_path,
    normalize_local_path,
    safe_sqlite_copy,
)
from vscode_logic.database_locator import db_candidates

RECENT_KEY_QUERY = """
    SELECT key, value
    FROM ItemTable
    WHERE key = 'history.recentlyOpenedPathsList'
       OR key LIKE 'history.recentlyOpenedPathsList.%'
"""


def decode_value(value: Any) -> str:
    """Decode SQLite values that may be stored as bytes or strings."""
    if isinstance(value, bytes):
        for enc in ("utf-8", "utf-16", "utf-16-le"):
            try:
                return value.decode(enc)
            except UnicodeDecodeError:
                continue
        log.warning(
            "Failed to decode SQLite bytes with UTF-8/UTF-16; "
            "falling back to replacement characters."
        )
        return value.decode("utf-8", errors="replace")
    return str(value)


def uri_to_path(value: Any) -> str | None:
    """Convert a VS Code URI object or string into a local filesystem path."""
    if not value:
        return None

    if isinstance(value, dict):
        scheme = value.get("scheme")
        if scheme and scheme not in {"file", "path"}:
            return None

        for key in ("fsPath", "path"):
            raw = value.get(key)
            if isinstance(raw, str) and raw:
                return str(Path(unquote(raw)).expanduser())

        external = value.get("external")
        if isinstance(external, str):
            return uri_to_path(external)
        return None

    if not isinstance(value, str):
        return None

    raw = value.strip()
    if raw.startswith(("file:", "path:")):
        parsed = urlparse(raw)
        if parsed.path:
            return str(Path(unquote(parsed.path)).expanduser())
        return None

    if raw.startswith("/") or raw.startswith("~"):
        return str(Path(unquote(raw)).expanduser())

    return None


def item_from_entry(
    entry: Any,
    source: str,
    excluded_directories: list[str] | None = None,
    excluded_extensions: list[str] | None = None,
) -> dict[str, Any] | None:
    """Convert one VS Code recent entry into a normalized item dict."""
    if not isinstance(entry, dict):
        return None

    kind = "unknown"
    path: str | None = None

    if "fileUri" in entry:
        kind = "file"
        path = uri_to_path(entry.get("fileUri"))
    elif "folderUri" in entry:
        kind = "folder"
        path = uri_to_path(entry.get("folderUri"))
    elif "workspace" in entry and isinstance(entry["workspace"], dict):
        kind = "workspace"
        path = uri_to_path(entry["workspace"].get("configPath"))

    if not path:
        return None

    expanded = str(Path(path).expanduser())
    if is_path_blacklisted(expanded, excluded_directories) or (
        kind == "file" and is_extension_excluded(expanded, excluded_extensions)
    ):
        log.debug(
            "Skipping blacklisted path extracted from %s: '%s'",
            source,
            expanded,
        )
        return None

    item_type = (
        "folder"
        if kind == "folder"
        else ("workspace" if kind == "workspace" else "file")
    )
    resolved_path = Path(expanded)
    label = entry.get("label") or resolved_path.name or expanded

    return {
        "name": str(label),
        "path": expanded,
        "kind": item_type,
        "source": source,
        "exists": resolved_path.exists(),
    }


def extract_items_from_json(
    raw_json: str,
    source: str,
    excluded_directories: list[str] | None = None,
    excluded_extensions: list[str] | None = None,
) -> list[dict[str, Any]]:
    """Extract recent file, folder, and workspace items from VS Code JSON."""
    try:
        data = json.loads(raw_json)
    except json.JSONDecodeError as exc:
        log.warning(f"Failed to parse JSON payload from {source}: {exc}")
        return []

    entries: list[Any] = []
    if isinstance(data, dict) and isinstance(data.get("entries"), list):
        entries = data["entries"]
    elif isinstance(data, list):
        entries = data

    items: list[dict[str, Any]] = []
    for entry in entries:
        item = item_from_entry(
            entry, source, excluded_directories, excluded_extensions
        )
        if item:
            items.append(item)
    return items


def read_state_db(
    db_path: Path,
    source: str,
    excluded_directories: list[str] | None = None,
    excluded_extensions: list[str] | None = None,
) -> list[dict[str, Any]]:
    """Read the VS Code Open Recent key from one state DB safely via copy."""
    if not db_path.exists():
        return []

    try:
        with safe_sqlite_copy(db_path, prefix="vscode-recents-") as conn:
            rows = conn.execute(RECENT_KEY_QUERY).fetchall()
    except sqlite3.OperationalError as exc:
        log.error(
            f"SQLite operational failure reading database '{db_path}': {exc}"
        )
        return []

    items: list[dict[str, Any]] = []
    for _key, value in rows:
        items.extend(
            extract_items_from_json(
                decode_value(value),
                source,
                excluded_directories,
                excluded_extensions,
            )
        )
    return items


def inspect_databases() -> dict[str, Any]:
    """Return debug information about all detected VS Code databases."""
    databases: list[dict[str, Any]] = []

    for source, db_path in db_candidates():
        entry: dict[str, Any] = {
            "source": source,
            "path": str(db_path),
            "exists": db_path.exists(),
        }

        if not db_path.exists():
            databases.append(entry)
            continue

        try:
            entry["sizeBytes"] = db_path.stat().st_size
            with safe_sqlite_copy(db_path, prefix="vscode-recents-") as conn:
                all_history_rows = conn.execute(
                    """
                    SELECT key, length(value)
                    FROM ItemTable
                    WHERE key LIKE '%history%' OR key LIKE '%recent%'
                    ORDER BY key
                    """
                ).fetchall()
                open_recent_rows = conn.execute(RECENT_KEY_QUERY).fetchall()

            entry["historyOrRecentKeys"] = [
                {"key": key, "valueLength": length}
                for key, length in all_history_rows
            ]
            entry["openRecentItemsFound"] = sum(
                len(extract_items_from_json(decode_value(value), source))
                for _key, value in open_recent_rows
            )
        except (OSError, sqlite3.Error) as exc:
            log.warning(f"Error inspecting database at '{db_path}': {exc}")
            entry["error"] = str(exc)

        databases.append(entry)

    return {"ok": True, "databases": databases}


def dedupe(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Deduplicate items by canonical path, resolving symlinks cleanly."""
    seen: dict[str, dict[str, Any]] = {}
    out: list[dict[str, Any]] = []
    for item in items:
        key = normalize_local_path(item["path"])
        existing = seen.get(key)
        if existing is not None:
            preferred = choose_preferred_path(existing["path"], item["path"])
            if preferred != existing["path"]:
                old_name = Path(existing["path"]).name
                existing["path"] = preferred
                if existing["name"] == old_name:
                    existing["name"] = Path(preferred).name or preferred
            continue
        copy_item = dict(item)
        seen[key] = copy_item
        out.append(copy_item)
    return out


def find_recent(
    limit: int,
    include_missing: bool,
    db_override: str | None = None,
    excluded_directories: list[str] | None = None,
    excluded_extensions: list[str] | None = None,
    force_refresh: bool = False,
) -> dict[str, Any]:
    """Find recent files and folders from detected VS Code databases."""
    errors: list[str] = []
    items: list[dict[str, Any]] = []
    checked: list[dict[str, Any]] = []
    source_used = "auto"

    if db_override:
        override_path = Path(db_override).expanduser()
        if not override_path.is_file():
            msg = f"Configured VS Code database not found: {override_path}"
            log.warning(msg)
            return {
                "ok": False,
                "source": "override",
                "items": [],
                "errors": [msg],
                "checked": [
                    {
                        "source": "override",
                        "path": str(override_path),
                        "exists": False,
                    }
                ],
            }
        candidates = [("override", override_path)]
    else:
        candidates = db_candidates(force_refresh=force_refresh)

    for source, db_path in candidates:
        checked_entry: dict[str, Any] = {
            "source": source,
            "path": str(db_path),
            "exists": db_path.exists(),
        }
        checked.append(checked_entry)

        if not db_path.exists():
            continue

        try:
            found = read_state_db(
                db_path, source, excluded_directories, excluded_extensions
            )
            checked_entry["openRecentItemsFound"] = len(found)
        except (OSError, sqlite3.Error) as exc:
            log.warning(
                f"Error reading from candidate database '{db_path}': {exc}"
            )
            checked_entry["error"] = str(exc)
            errors.append(f"{db_path}: {exc}")
            continue

        if found:
            source_used = source
            items.extend(found)

    items = dedupe(items)

    if not include_missing:
        items = [item for item in items if item["exists"]]

    return {
        "ok": len(errors) == 0 or len(items) > 0,
        "source": source_used,
        "items": items[:limit],
        "errors": errors,
        "checked": checked,
    }


def fetch_vscode_items(
    limit: int = 40,
    include_missing: bool = False,
    db_override: str | None = None,
    excluded_directories: list[str] | None = None,
    excluded_extensions: list[str] | None = None,
    force_refresh: bool = False,
) -> tuple[list[dict[str, Any]], list[str]]:
    """Fetch VS Code items alongside any errors encountered."""
    try:
        result = find_recent(
            limit=limit,
            include_missing=include_missing,
            db_override=db_override,
            excluded_directories=excluded_directories,
            excluded_extensions=excluded_extensions,
            force_refresh=force_refresh,
        )
    except (OSError, sqlite3.Error, ValueError) as exc:
        log.error(f"Error loading VS Code items: {exc}")
        return [], [f"VS Code: {exc}"]

    raw_items = result.get("items", [])
    formatted = [
        {
            "name": item["name"],
            "path": item["path"],
            "kind": item["kind"],
            "exists": bool(item.get("exists", True)),
        }
        for item in raw_items
    ]
    return formatted, list(result.get("errors", []))


# Backwards-compatible wrapper returning only the formatted VS Code item list.
def get_vscode_items(
    limit: int,
    include_missing: bool = False,
    db_override: str | None = None,
    excluded_directories: list[str] | None = None,
    excluded_extensions: list[str] | None = None,
) -> list[dict[str, Any]]:
    items, _errors = fetch_vscode_items(
        limit=limit,
        include_missing=include_missing,
        db_override=db_override,
        excluded_directories=excluded_directories,
        excluded_extensions=excluded_extensions,
    )
    return items
