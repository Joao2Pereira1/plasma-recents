#!/usr/bin/env python3

"""Shared XDG directory helpers, path normalization, and atomic JSON I/O."""

from contextlib import contextmanager
from datetime import date, datetime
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
_storage_warnings: list[str] = []


def record_storage_warning(message: str) -> None:
    """Record a user-facing storage warning for the current CLI run."""
    if message and message not in _storage_warnings:
        _storage_warnings.append(message)


def consume_storage_warnings() -> list[str]:
    """Return and clear accumulated storage warnings for the current run."""
    warnings = list(_storage_warnings)
    _storage_warnings.clear()
    return warnings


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
    directory.mkdir(parents=True, exist_ok=True, mode=0o700)
    try:
        directory.chmod(0o700)
    except OSError as exc:
        log.debug(
            "Could not restrict permissions for '%s': %s", directory, exc
        )
    return directory


# Return the widget cache directory, creating it if missing.
def widget_cache_dir() -> Path:
    directory = xdg_cache_home() / WIDGET_DIR_NAME
    directory.mkdir(parents=True, exist_ok=True, mode=0o700)
    try:
        directory.chmod(0o700)
    except OSError as exc:
        log.debug(
            "Could not restrict permissions for '%s': %s", directory, exc
        )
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


def archive_corrupt_json(path: Path) -> Path | None:
    """Copy a corrupt JSON file to a timestamped backup before overwriting."""
    if not path.is_file() or path.stat().st_size == 0:
        return None
    try:
        with open(path, "r", encoding="utf-8") as handle:
            json.load(handle)
        return None
    except json.JSONDecodeError:
        pass
    except OSError:
        return None

    timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    candidate = path.with_name(f"{path.stem}.corrupt.{timestamp}{path.suffix}")
    counter = 1
    while candidate.exists():
        candidate = path.with_name(
            f"{path.stem}.corrupt.{timestamp}-{counter}{path.suffix}"
        )
        counter += 1
    try:
        shutil.copy2(path, candidate)
        msg = (
            f"Corrupted '{path.name}' was archived to '{candidate.name}' "
            "before saving."
        )
        log.warning(msg)
        record_storage_warning(msg)
        return candidate
    except OSError as exc:
        log.warning(f"Could not archive corrupted JSON '{path}': {exc}")
        return None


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
    except json.JSONDecodeError as exc:
        log.warning(f"Failed to read JSON file '{path}': {exc}")
        record_storage_warning(
            f"Invalid JSON in '{path.name}'; using defaults "
            "(original file preserved)."
        )
        return None, False
    except OSError as exc:
        log.warning(f"Failed to read JSON file '{path}': {exc}")
        return None, False


def write_json_atomic(path: Path, payload: Any) -> bool:
    """Atomically write JSON via temp file, flush, fsync, and os.replace."""
    path.parent.mkdir(parents=True, exist_ok=True)
    archive_corrupt_json(path)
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
        try:
            os.chmod(temp_path, 0o600)
        except OSError as exc:
            log.debug(
                "Could not restrict permissions for '%s': %s", temp_path, exc
            )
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
