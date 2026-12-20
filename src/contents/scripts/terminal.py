#!/usr/bin/env python3

"""Terminal emulator detection and safe command launching."""

import os
import shutil
import subprocess
from pathlib import Path
from typing import Any

from logger import log
from utils.storage import validate_safe_target_path, xdg_config_home

TERMINAL_EDITORS = {
    "vim",
    "nvim",
    "vi",
    "nano",
    "micro",
    "emacs",
    "helix",
    "hx",
    "ranger",
    "nnn",
    "lf",
}

KNOWN_TERMINALS = (
    "konsole",
    "kitty",
    "alacritty",
    "foot",
    "wezterm",
    "gnome-terminal",
    "xfce4-terminal",
    "xterm",
)

PREFERRED_TERMINAL_EDITORS = (
    "micro",
    "nvim",
    "vim",
    "nano",
    "vi",
)


def _kde_configured_terminal() -> str | None:
    kdeglobals = xdg_config_home() / "kdeglobals"
    if not kdeglobals.is_file():
        return None
    try:
        for raw_line in kdeglobals.read_text(encoding="utf-8").splitlines():
            line = raw_line.strip()
            if line.startswith("TerminalApplication="):
                value = line.split("=", 1)[1].strip()
                if value:
                    return value.split()[0]
    except OSError as exc:
        log.warning(f"Failed to read kdeglobals: {exc}")
    return None


def _resolve_executable(candidate: str | None) -> str | None:
    if not candidate or not isinstance(candidate, str):
        return None
    name = candidate.strip()
    if not name:
        return None
    path = Path(name).expanduser()
    if path.is_absolute() and path.is_file() and os.access(path, os.X_OK):
        return str(path)
    return shutil.which(name)


def detect_terminal(configured_terminal: str | None = None) -> str | None:
    """Detect the user's preferred terminal emulator executable."""
    candidates: list[str | None] = [
        configured_terminal,
        "xdg-terminal-exec",
        os.environ.get("TERMINAL"),
        _kde_configured_terminal(),
        *KNOWN_TERMINALS,
    ]
    for candidate in candidates:
        resolved = _resolve_executable(candidate)
        if resolved:
            return resolved
    return None


def detect_terminal_editor(
    configured_editor: str | None = None,
) -> str | None:
    """Detect preferred CLI editor (configured path/name or fallback)."""
    candidates: list[str | None] = [
        configured_editor,
        os.environ.get("VISUAL"),
        os.environ.get("EDITOR"),
        *PREFERRED_TERMINAL_EDITORS,
    ]
    for candidate in candidates:
        resolved = _resolve_executable(candidate)
        if resolved:
            return resolved
        if isinstance(candidate, str) and candidate.strip():
            first_token = candidate.strip().split()[0]
            resolved = _resolve_executable(first_token)
            if resolved:
                return resolved
    return None


def build_terminal_command(
    terminal_bin: str,
    workdir: str,
    exec_command: list[str] | None = None,
) -> list[str]:
    """Build structured argv list to open a terminal or run a CLI command."""
    name = Path(terminal_bin).name.lower()
    extra = list(exec_command) if exec_command else []

    if name == "xdg-terminal-exec":
        return [terminal_bin, *extra]
    if name == "konsole":
        args = [terminal_bin, "--workdir", workdir]
        return [*args, "-e", *extra] if extra else args
    if name == "kitty":
        args = [terminal_bin, "--directory", workdir]
        return [*args, *extra] if extra else args
    if name == "alacritty":
        args = [terminal_bin, "--working-directory", workdir]
        return [*args, "-e", *extra] if extra else args
    if name == "foot":
        args = [terminal_bin, "-D", workdir]
        return [*args, *extra] if extra else args
    if name == "wezterm":
        args = [terminal_bin, "start", "--cwd", workdir]
        return [*args, "--", *extra] if extra else args
    if name == "gnome-terminal":
        args = [terminal_bin, "--working-directory", workdir]
        return [*args, "--", *extra] if extra else args
    if name == "xfce4-terminal":
        args = [terminal_bin, "--working-directory", workdir]
        return [*args, "-x", *extra] if extra else args

    return [terminal_bin, "-e", *extra] if extra else [terminal_bin]


def is_terminal_app(
    app_entry: dict[str, Any] | None, command: list[str]
) -> bool:
    """Return True if the application requires a terminal emulator."""
    if app_entry and app_entry.get("terminal") is True:
        return True
    if command:
        return Path(command[0]).name.lower() in TERMINAL_EDITORS
    return False


def open_terminal(
    target_path: str,
    exec_command: list[str] | None = None,
    configured_terminal: str | None = None,
) -> dict[str, Any]:
    """Open a terminal in target_path (or its parent dir if a file)."""
    expanded, validation_error = validate_safe_target_path(target_path)
    if validation_error or expanded is None:
        return {"ok": False, "error": validation_error or "No path provided."}

    if not expanded.exists():
        msg = f"Item no longer exists: {expanded}"
        log.warning(msg)
        return {"ok": False, "error": msg, "missing": True}

    workdir = str(expanded if expanded.is_dir() else expanded.parent)
    terminal_bin = detect_terminal(configured_terminal)
    if not terminal_bin:
        msg = "No terminal emulator found on the system."
        log.error(msg)
        return {"ok": False, "error": msg}

    command = build_terminal_command(terminal_bin, workdir, exec_command)
    try:
        log.info(f"Launching terminal command in '{workdir}': {command}")
        subprocess.Popen(
            command,
            cwd=workdir,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
        )
        return {"ok": True, "command": command, "workdir": workdir}
    except OSError as exc:
        msg = f"Could not start terminal '{terminal_bin}': {exc}"
        log.error(msg)
        return {"ok": False, "error": msg, "command": command}


def edit_in_terminal(
    target_path: str,
    configured_editor: str | None = None,
    configured_terminal: str | None = None,
) -> dict[str, Any]:
    """Open an existing file directly in a CLI editor inside a terminal."""
    expanded, validation_error = validate_safe_target_path(target_path)
    if validation_error or expanded is None:
        return {"ok": False, "error": validation_error or "No path provided."}

    if not expanded.exists():
        msg = f"Item no longer exists: {expanded}"
        log.warning(msg)
        return {"ok": False, "error": msg, "missing": True}

    if not expanded.is_file():
        return {
            "ok": False,
            "error": "Edit in Terminal is only available for files.",
        }

    editor_bin = detect_terminal_editor(configured_editor)
    if not editor_bin:
        msg = (
            "No CLI editor found. Configure one in settings or install "
            "micro, nvim, vim, or nano."
        )
        log.warning(msg)
        return {"ok": False, "error": msg}

    result = open_terminal(
        str(expanded),
        exec_command=[editor_bin, str(expanded)],
        configured_terminal=configured_terminal,
    )
    if result.get("ok"):
        result["editor"] = Path(editor_bin).name
    return result
