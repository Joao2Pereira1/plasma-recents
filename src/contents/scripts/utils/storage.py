#!/usr/bin/env python3

"""Shared XDG directory helpers, path normalization, and atomic JSON I/O."""

from contextlib import contextmanager
from datetime import date
import json
import os
from pathlib import Path
import shutil
import sqlite3
import tempfile
from typing import Any, Iterator

from logger import log

WIDGET_DIR_NAME = "recents-tracker-widget"
LOG_DIR_NAME = "recent-tracker"


# Return the user's XDG config base directory.
def xdg_config_home() -> Path:
    return Path(os.environ.get("XDG_CONFIG_HOME") or "~/.config").expanduser()


# Return the user's XDG data base directory.
def xdg_data_home() -> Path:
    return Path(
        os.environ.get("XDG_DATA_HOME") or "~/.local/share"
    ).expanduser()


# Return the user's XDG cache base directory.
def xdg_cache_home() -> Path:
    return Path(os.environ.get("XDG_CACHE_HOME") or "~/.cache").expanduser()


# Return the user's XDG state base directory.
def xdg_state_home() -> Path:
    return Path(
        os.environ.get("XDG_STATE_HOME") or "~/.local/state"
    ).expanduser()


# Return the widget config directory, creating it if missing.
def widget_config_dir() -> Path:
    directory = xdg_config_home() / WIDGET_DIR_NAME
    directory.mkdir(parents=True, exist_ok=True)
    return directory


# Return the widget cache directory, creating it if missing.
def widget_cache_dir() -> Path:
    directory = xdg_cache_home() / WIDGET_DIR_NAME
    directory.mkdir(parents=True, exist_ok=True)
    return directory


# Return a normalized absolute local filesystem path string.
def normalize_local_path(path: str) -> str:
    try:
        return str(Path(path).expanduser().resolve(strict=False))
    except (OSError, RuntimeError):
        return os.path.abspath(os.path.normpath(os.path.expanduser(path)))


def choose_preferred_path(existing_path: str, candidate_path: str) -> str:
    """Choose the cleaner display path when two paths share one target."""
    if existing_path == candidate_path:
        return existing_path

    existing_is_link = Path(existing_path).is_symlink()
    candidate_is_link = Path(candidate_path).is_symlink()

    if len(candidate_path) != len(existing_path):
        return (
            candidate_path
            if len(candidate_path) < len(existing_path)
            else existing_path
        )

    if existing_is_link and not candidate_is_link:
        return candidate_path
    return existing_path


@contextmanager
def safe_sqlite_copy(
    db_path: Path, prefix: str = "recents-sqlite-"
) -> Iterator[sqlite3.Connection]:
    """Copy a SQLite DB (and WAL/SHM sidecars) to a temp dir and connect."""
    with tempfile.TemporaryDirectory(prefix=prefix) as temp_dir:
        copied = Path(temp_dir) / db_path.name
        try:
            shutil.copyfile(db_path, copied)
            for suffix in ("-wal", "-shm"):
                sidecar = Path(f"{db_path}{suffix}")
                if sidecar.is_file():
                    shutil.copyfile(sidecar, Path(f"{copied}{suffix}"))
        except OSError as exc:
            log.error(
                f"Failed to create temporary copy of database "
                f"'{db_path}': {exc}"
            )
            raise

        conn = sqlite3.connect(copied)
        try:
            yield conn
        finally:
            conn.close()


def validate_due_date(raw_due: Any) -> tuple[str, str | None]:
    """Validate an optional ISO YYYY-MM-DD due date string."""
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


def validate_safe_target_path(raw_path: Any) -> tuple[Path | None, str | None]:
    """Validate that a user-supplied target path is absolute and non-option."""
    if not isinstance(raw_path, str) or not raw_path.strip():
        return None, "No path provided."

    if raw_path.startswith("-"):
        return None, f"Invalid path starting with '-': {raw_path}"

    expanded = Path(raw_path).expanduser()
    if not expanded.is_absolute():
        return None, f"Path must be absolute: {raw_path}"

    return expanded, None


def read_json_file(path: Path) -> tuple[Any, bool]:
    """Read and parse a JSON file without modifying it on failure.

    Args:
        path: Path to the JSON file.

    Returns:
        Tuple of (parsed_data, loaded_ok). Returns (None, False) when the
        file is missing, empty, unreadable, or contains invalid JSON.
    """
    if not path.exists() or path.stat().st_size == 0:
        return None, False

    try:
        with open(path, "r", encoding="utf-8") as handle:
            return json.load(handle), True
    except (OSError, json.JSONDecodeError) as exc:
        log.warning(f"Failed to read JSON file '{path}': {exc}")
        return None, False


def write_json_atomic(path: Path, payload: Any) -> bool:
    """Atomically write JSON via temp file, flush, fsync, and os.replace."""
    path.parent.mkdir(parents=True, exist_ok=True)
    temp_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=path.parent,
            prefix=f".{path.name}.",
            suffix=".tmp",
            delete=False,
        ) as handle:
            temp_path = Path(handle.name)
            json.dump(payload, handle, indent=4, ensure_ascii=False)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temp_path, path)
        return True
    except OSError as exc:
        log.error(f"Failed to write JSON file '{path}': {exc}")
        if temp_path is not None:
            try:
                temp_path.unlink(missing_ok=True)
            except OSError:
                pass
        return False
