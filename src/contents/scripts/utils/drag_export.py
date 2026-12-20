#!/usr/bin/env python3

"""Create and clean temporary ZIP files used for folder drag-and-drop."""

import os
from pathlib import Path
import shutil
import time
import uuid
import zipfile
from typing import Any

from logger import log
from utils.storage import widget_cache_dir

EXPORT_MAX_AGE_SECONDS = 24 * 60 * 60
MAX_EXPORT_BYTES = 80 * 1024 * 1024
MAX_EXPORT_FILES = 2000
EXCLUDED_DIRECTORIES = {
    ".git",
    ".hg",
    ".idea",
    ".mypy_cache",
    ".nox",
    ".pytest_cache",
    ".ruff_cache",
    ".svn",
    ".tox",
    ".venv",
    "__pycache__",
    "build",
    "bower_components",
    "coverage",
    "DerivedData",
    "dist",
    "env",
    "node_modules",
    "Pods",
    "target",
    "venv",
    "vendor",
}


class _ExportLimitError(Exception):
    """Raised when a folder exceeds ZIP & Drag size or file count limits."""


def _format_size_limit(num_bytes: int) -> str:
    megabyte = 1024 * 1024
    if num_bytes >= megabyte:
        if num_bytes % megabyte == 0:
            return f"{num_bytes // megabyte} MB"
        return f"{num_bytes / megabyte:.1f} MB"
    return f"{num_bytes} bytes"


def export_directory() -> Path:
    """Return the private XDG cache directory for drag-export archives."""
    path = widget_cache_dir() / "drag-exports"
    path.mkdir(parents=True, exist_ok=True, mode=0o700)
    try:
        path.chmod(0o700)
    except OSError as exc:
        log.warning(f"Could not restrict permissions for '{path}': {exc}")
    return path


def cleanup_stale_exports(
    directory: Path | None = None,
    now: float | None = None,
) -> None:
    """Remove abandoned export files older than the retention window."""
    export_dir = directory or export_directory()
    current_time = now if now is not None else time.time()
    if not export_dir.exists():
        return

    try:
        children = list(export_dir.iterdir())
    except OSError as exc:
        log.warning(f"Could not inspect drag export directory: {exc}")
        return

    for child in children:
        if child.is_symlink():
            continue
        try:
            age = current_time - child.stat().st_mtime
            if age <= EXPORT_MAX_AGE_SECONDS:
                continue
            if child.is_dir() and len(child.name) == 32:
                try:
                    uuid.UUID(hex=child.name)
                except ValueError:
                    continue
                shutil.rmtree(child)
            elif child.suffix == ".zip" or child.name.startswith(".tmp-"):
                if child.is_file():
                    child.unlink()
        except OSError as exc:
            log.warning(f"Could not remove stale drag export '{child}': {exc}")


def create_folder_zip(
    folder_path: str,
    max_bytes: int = MAX_EXPORT_BYTES,
    max_files: int = MAX_EXPORT_FILES,
) -> dict[str, Any]:
    """Create a fast temporary ZIP of a folder with strict size/file limits."""
    if not isinstance(folder_path, str) or not folder_path.strip():
        return {"ok": False, "error": "No folder path provided."}

    lexical_source = Path(folder_path).expanduser()
    if lexical_source.is_symlink():
        return {
            "ok": False,
            "error": "Symbolic-link folders cannot be exported.",
        }

    try:
        source = lexical_source.resolve(strict=True)
    except (OSError, RuntimeError) as exc:
        return {"ok": False, "error": f"Could not access folder: {exc}"}

    if not source.is_dir():
        return {"ok": False, "error": "The selected path is not a folder."}
    if not source.name:
        return {
            "ok": False,
            "error": "The selected folder has no usable name.",
        }

    export_dir = export_directory()
    cleanup_stale_exports(export_dir)
    token = uuid.uuid4().hex
    token_dir = export_dir / token
    archive_path = token_dir / f"{source.name}.zip"
    temporary_path = token_dir / ".archive.tmp"

    def raise_walk_error(error: OSError) -> None:
        raise error

    file_count = 0
    total_bytes = 0

    try:
        token_dir.mkdir(mode=0o700)
        with zipfile.ZipFile(
            temporary_path,
            mode="w",
            compression=zipfile.ZIP_STORED,
        ) as archive:
            archive.writestr(f"{source.name}/", "")
            for root, directories, filenames in os.walk(
                source,
                topdown=True,
                onerror=raise_walk_error,
                followlinks=False,
            ):
                current = Path(root)
                directories[:] = [
                    name
                    for name in directories
                    if not name.startswith(".")
                    and name not in EXCLUDED_DIRECTORIES
                    and not (current / name).is_symlink()
                ]
                relative_dir = current.relative_to(source)
                archive_dir = Path(source.name) / relative_dir

                if relative_dir != Path("."):
                    archive.write(
                        current,
                        f"{archive_dir.as_posix().rstrip('/')}/",
                    )

                for filename in filenames:
                    file_path = current / filename
                    if filename.startswith(".") or file_path.is_symlink():
                        continue
                    file_count += 1
                    if file_count > max_files:
                        raise _ExportLimitError(
                            "Folder exceeds the ZIP & Drag limit of "
                            f"{max_files} files."
                        )
                    total_bytes += file_path.stat().st_size
                    if total_bytes > max_bytes:
                        limit_label = _format_size_limit(max_bytes)
                        raise _ExportLimitError(
                            "Folder exceeds the ZIP & Drag size limit of "
                            f"{limit_label}."
                        )
                    archive_name = (archive_dir / filename).as_posix()
                    archive.write(
                        file_path,
                        archive_name,
                        compress_type=zipfile.ZIP_STORED,
                    )

        temporary_path.chmod(0o600)
        temporary_path.replace(archive_path)
    except _ExportLimitError as exc:
        shutil.rmtree(token_dir, ignore_errors=True)
        log.warning(f"ZIP export blocked for '{source}': {exc}")
        return {
            "ok": False,
            "limit_exceeded": True,
            "error": str(exc),
        }
    except (OSError, RuntimeError, ValueError, zipfile.BadZipFile) as exc:
        shutil.rmtree(token_dir, ignore_errors=True)
        log.warning(f"Could not create ZIP for '{source}': {exc}")
        return {"ok": False, "error": f"Could not create folder ZIP: {exc}"}

    return {
        "ok": True,
        "token": token,
        "path": str(archive_path),
        "url": archive_path.as_uri(),
        "name": f"{source.name}.zip",
        "file_count": file_count,
        "bytes": total_bytes,
    }


def cleanup_drag_export(token: str) -> dict[str, Any]:
    """Remove one archive created by create_folder_zip()."""
    if not isinstance(token, str) or len(token) != 32:
        return {"ok": False, "error": "Invalid drag export identifier."}
    try:
        uuid.UUID(hex=token)
    except ValueError:
        return {"ok": False, "error": "Invalid drag export identifier."}

    token_dir = export_directory() / token
    if token_dir.is_symlink():
        return {"ok": False, "error": "Invalid drag export file."}
    try:
        shutil.rmtree(token_dir, ignore_errors=False)
    except FileNotFoundError:
        pass
    except OSError as exc:
        log.warning(f"Could not remove drag export '{token_dir}': {exc}")
        return {"ok": False, "error": "Could not remove temporary ZIP."}
    return {"ok": True, "removed": True}
