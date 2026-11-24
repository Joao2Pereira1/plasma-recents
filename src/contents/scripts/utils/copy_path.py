#!/usr/bin/env python3

"""Copy file or folder paths to the user clipboard."""

import os
import shutil
import subprocess
from typing import Any

from logger import log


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


def copy_path_result(path: str) -> dict[str, Any]:
    """Copy a path to the system clipboard and return a structured result."""
    if not isinstance(path, str) or not path:
        return {"ok": False, "error": "No path provided to copy."}

    command = _clipboard_command(get_session_type())
    if not command:
        msg = "No clipboard tool found (requires wl-copy or xclip)."
        log.warning(msg)
        return {"ok": False, "error": msg}

    try:
        subprocess.run(command, input=path, text=True, check=True)
        return {"ok": True, "path": path}
    except (FileNotFoundError, subprocess.CalledProcessError, OSError) as exc:
        msg = f"Failed to copy path to clipboard: {exc}"
        log.warning(msg)
        return {"ok": False, "error": msg}


# Copy path to user clipboard and return whether the operation succeeded.
def copy_to_clipboard(path: str) -> bool:
    return bool(copy_path_result(path).get("ok"))
