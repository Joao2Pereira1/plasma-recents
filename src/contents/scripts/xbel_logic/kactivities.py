#!/usr/bin/env python3

"""Read-only reader for KDE's kactivitymanagerd recent resource database."""

import os
from pathlib import Path
import sqlite3
from typing import Any
from urllib.parse import unquote, urlparse

from logger import log
from utils.blacklist import is_extension_excluded, is_path_blacklisted
from utils.storage import safe_sqlite_copy, xdg_data_home

KACTIVITIES_QUERY = """
    SELECT targettedResource, MAX(lastUpdate) AS last_ts
    FROM ResourceScoreCache
    WHERE targettedResource IS NOT NULL
      AND targettedResource != ''
    GROUP BY targettedResource
    ORDER BY last_ts DESC
"""


def kactivities_db_path() -> Path:
    """Return the path to KDE's kactivitymanagerd SQLite database."""
    return xdg_data_home() / "kactivitymanagerd" / "resources" / "database"


def _resource_to_local_path(resource: Any) -> str | None:
    if not isinstance(resource, str):
        return None
    raw = resource.strip()
    if not raw:
        return None
    if raw.startswith("file://"):
        parsed = urlparse(raw)
        if parsed.netloc and parsed.netloc not in {"localhost"}:
            return None
        path = unquote(parsed.path)
        return path if path.startswith("/") else None
    if raw.startswith("/"):
        return raw
    return None


def _coerce_timestamp(value: Any) -> int:
    try:
        ts = int(float(value))
        return ts if ts > 0 else 0
    except (TypeError, ValueError):
        return 0


def get_kactivity_recent_items(
    limit: int,
    include_missing: bool = False,
    excluded_directories: list[str] | None = None,
    excluded_extensions: list[str] | None = None,
    db_path: Path | None = None,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Extract recent local files and folders from kactivitymanagerd safely."""
    target_db = db_path or kactivities_db_path()
    recent_files: list[dict[str, Any]] = []
    recent_dirs: list[dict[str, Any]] = []

    if not target_db.is_file():
        return recent_files, recent_dirs

    try:
        with safe_sqlite_copy(target_db, prefix="kactivities-") as conn:
            rows = conn.execute(KACTIVITIES_QUERY).fetchall()
    except (OSError, sqlite3.Error) as exc:
        log.warning(
            f"Could not read kactivitymanagerd DB '{target_db}': {exc}"
        )
        return recent_files, recent_dirs

    for resource, raw_ts in rows:
        local_path = _resource_to_local_path(resource)
        if not local_path:
            continue

        timestamp = _coerce_timestamp(raw_ts)
        if os.path.isfile(local_path):
            if not is_path_blacklisted(
                local_path, excluded_directories
            ) and not is_extension_excluded(
                local_path,
                excluded_extensions,
                is_known_file=True,
            ):
                recent_files.append(
                    {
                        "name": os.path.basename(local_path) or local_path,
                        "path": local_path,
                        "exists": True,
                        "timestamp": timestamp,
                    }
                )
            parent_dir = os.path.dirname(local_path)
            if os.path.isdir(parent_dir) and not is_path_blacklisted(
                parent_dir, excluded_directories
            ):
                recent_dirs.append(
                    {
                        "name": os.path.basename(parent_dir) or parent_dir,
                        "path": parent_dir,
                        "exists": True,
                        "timestamp": timestamp,
                    }
                )
        elif os.path.isdir(local_path):
            if not is_path_blacklisted(local_path, excluded_directories):
                recent_dirs.append(
                    {
                        "name": os.path.basename(local_path) or local_path,
                        "path": local_path,
                        "exists": True,
                        "timestamp": timestamp,
                    }
                )
        elif include_missing and not is_path_blacklisted(
            local_path, excluded_directories
        ) and not is_extension_excluded(local_path, excluded_extensions):
            recent_files.append(
                {
                    "name": os.path.basename(local_path) or local_path,
                    "path": local_path,
                    "exists": False,
                    "timestamp": timestamp,
                }
            )

        if len(recent_files) >= limit * 2 and len(recent_dirs) >= limit * 2:
            break

    return recent_files, recent_dirs
