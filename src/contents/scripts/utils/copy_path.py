#!/usr/bin/env python3

"""Copy paths, file contents, or folder file lists to the user clipboard."""

import os
import shutil
import subprocess
from typing import Any

from logger import log
from utils.storage import validate_safe_target_path

MAX_COPY_CONTENT_BYTES = 5 * 1024 * 1024
CLIPBOARD_TIMEOUT_SECONDS = 5


# Return the current graphical session type or infer from display env vars.
def get_session_type() -> str:
    session_type = os.environ.get("XDG_SESSION_TYPE", "").strip().lower()
    if session_type in {"wayland", "x11"}:
        return session_type
    if os.environ.get("WAYLAND_DISPLAY"):
        return "wayland"
    if os.environ.get("DISPLAY"):
        return "x11"
    return ""


def _clipboard_command(session_type: str) -> list[str] | None:
    if session_type == "wayland" and shutil.which("wl-copy"):
        return ["wl-copy"]
    if session_type == "x11" and shutil.which("xclip"):
        return ["xclip", "-selection", "clipboard"]
    if shutil.which("wl-copy"):
        return ["wl-copy"]
    if shutil.which("xclip"):
        return ["xclip", "-selection", "clipboard"]
    return None


def _copy_text_to_clipboard(text: str, label: str) -> str | None:
    command = _clipboard_command(get_session_type())
    if not command:
        msg = "No clipboard tool found (requires wl-copy or xclip)."
        log.warning(msg)
        return msg

    try:
        subprocess.run(
            command,
            input=text,
            text=True,
            check=True,
            timeout=CLIPBOARD_TIMEOUT_SECONDS,
        )
        return None
    except (
        FileNotFoundError,
        subprocess.CalledProcessError,
        subprocess.TimeoutExpired,
        OSError,
    ) as exc:
        msg = f"Failed to copy {label} to clipboard: {exc}"
        log.warning(msg)
        return msg


def copy_path_result(path: str) -> dict[str, Any]:
    """Copy a path to the system clipboard and return a structured result."""
    if not isinstance(path, str) or not path:
        return {"ok": False, "error": "No path provided to copy."}

    error = _copy_text_to_clipboard(path, "path")
    if error:
        return {"ok": False, "error": error}
    return {"ok": True, "path": path}


def copy_file_content_result(
    raw_path: str, max_bytes: int = MAX_COPY_CONTENT_BYTES
) -> dict[str, Any]:
    """Copy a UTF-8 text file's content to the system clipboard."""
    path, error = validate_safe_target_path(raw_path)
    if error or path is None:
        return {"ok": False, "error": error or "Invalid path."}

    if not path.exists():
        return {
            "ok": False,
            "missing": True,
            "error": f"Item no longer exists: {path}",
        }

    if not path.is_file():
        return {
            "ok": False,
            "error": "Cannot copy content: target is not a file.",
        }

    try:
        size = path.stat().st_size
        if size > max_bytes:
            limit_mb = max(1, round(max_bytes / (1024 * 1024)))
            return {
                "ok": False,
                "error": (
                    f"File is too large to copy (limit: {limit_mb} MB)."
                ),
            }
        with open(path, "rb") as handle:
            raw_bytes = handle.read(max_bytes + 1)
    except OSError as exc:
        msg = f"Could not read file '{path}': {exc}"
        log.warning(msg)
        return {"ok": False, "error": msg}

    if len(raw_bytes) > max_bytes:
        limit_mb = max(1, round(max_bytes / (1024 * 1024)))
        return {
            "ok": False,
            "error": f"File is too large to copy (limit: {limit_mb} MB).",
        }

    if not raw_bytes:
        return {"ok": False, "error": "File is empty."}

    if b"\x00" in raw_bytes:
        return {
            "ok": False,
            "error": "Cannot copy binary file content.",
        }

    try:
        text = raw_bytes.decode("utf-8")
    except UnicodeDecodeError:
        return {
            "ok": False,
            "error": "Cannot copy binary or non-UTF-8 file content.",
        }

    clip_error = _copy_text_to_clipboard(text, "file content")
    if clip_error:
        return {"ok": False, "error": clip_error}
    return {"ok": True, "path": str(path), "bytes": len(raw_bytes)}


def copy_folder_files_result(
    raw_path: str, include_hidden: bool = False
) -> dict[str, Any]:
    """Copy space-separated file names inside a folder without newlines."""
    path, error = validate_safe_target_path(raw_path)
    if error or path is None:
        return {"ok": False, "error": error or "Invalid path."}

    if not path.exists():
        return {
            "ok": False,
            "missing": True,
            "error": f"Item no longer exists: {path}",
        }

    if not path.is_dir():
        return {"ok": False, "error": "Target path is not a folder."}

    names: list[str] = []
    try:
        for entry in path.iterdir():
            if not include_hidden and entry.name.startswith("."):
                continue
            try:
                if entry.is_file():
                    names.append(entry.name)
            except OSError:
                continue
    except OSError as exc:
        msg = f"Could not list folder '{path}': {exc}"
        log.warning(msg)
        return {"ok": False, "error": msg}

    if not names:
        return {"ok": False, "error": "Folder contains no files."}

    names.sort(key=str.casefold)
    listing = " ".join(names)

    clip_error = _copy_text_to_clipboard(listing, "file list")
    if clip_error:
        return {"ok": False, "error": clip_error}
    return {
        "ok": True,
        "path": str(path),
        "count": len(names),
        "text": listing,
    }


# Copy path to user clipboard and return whether the operation succeeded.
def copy_to_clipboard(path: str) -> bool:
    return bool(copy_path_result(path).get("ok"))
