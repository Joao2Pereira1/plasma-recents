#!/usr/bin/env python3

"""Application registry and launcher for the "Open With" menu.

Handles everything related to opening a recent file or folder with a
chosen application:
- Persisted user configuration (apps.json) — read, write, defaults
- Registering new apps, including parsing .desktop launcher files
- Resolving an app identifier or command string into an argv list
- Validating target existence and spawning a detached process
"""

import mimetypes
import os
import shlex
import shutil
import subprocess
from pathlib import Path
from typing import Any

from config_loader import load_config
from history import record_app_usage, sort_apps_by_usage
from logger import log
from terminal import is_terminal_app, open_terminal
from utils.storage import (
    read_json_file,
    validate_safe_target_path,
    widget_config_dir,
    write_json_atomic,
)
from vscode_logic.vscode_registry import VSCODE_REGISTRY, get_vscode_commands

GENERIC_KNOWN_APPS: dict[str, tuple[str, str | None]] = {
    # Text Editors / IDEs
    "subl": ("Sublime Text", None),
    "zed": ("Zed", None),
    "kate": ("Kate", None),
    "kwrite": ("KWrite", None),
    "micro": ("Micro", None),
    "nano": ("Nano", None),
    "vim": ("Vim", None),
    "nvim": ("Neovim", None),
    "notepad++": ("Notepad++", None),
    "notepad": ("Notepad", None),
    "marktext": ("MarkText", None),
    "code": ("Visual Studio Code", None),
    "codium": ("VSCodium", None),
    "gedit": ("Text Editor (GEdit)", None),
    "geany": ("Geany", None),
    "emacs": ("Emacs", None),
    "atom": ("Atom", None),
    "pycharm": ("PyCharm", None),
    "clion": ("CLion", None),
    "idea": ("IntelliJ IDEA", None),
    "android-studio": ("Android Studio", None),
    "qtcreator": ("Qt Creator", None),
    "gnome-text-editor": ("Text Editor (GNOME)", None),
    "featherpad": ("FeatherPad", None),
    "leafpad": ("Leafpad", None),
    "xed": ("Xed", None),
    # File Managers
    "dolphin": ("Dolphin", None),
    "nemo": ("Nemo", None),
    "nautilus": ("Nautilus", None),
    "thunar": ("Thunar", None),
    "pcmanfm": ("PCManFM", None),
    "pcmanfm-qt": ("PCManFM-Qt", None),
    "krusader": ("Krusader", None),
    "ranger": ("Ranger", None),
    "nnn": ("nnn", None),
    "spacefm": ("SpaceFM", None),
    "caja": ("Caja", None),
    # Multimedia
    "vlc": ("VLC Media Player", None),
    "gimp": ("GIMP", None),
    "mpv": ("mpv", None),
    "mplayer": ("MPlayer", None),
    "audacious": ("Audacious", None),
    "audacity": ("Audacity", None),
    "clementine": ("Clementine", None),
    "rhythmbox": ("Rhythmbox", None),
    "elisa": ("Elisa", None),
    "kdenlive": ("Kdenlive", None),
    "shotcut": ("Shotcut", None),
    "inkscape": ("Inkscape", None),
    "krita": ("Krita", None),
    "blender": ("Blender", None),
    "gwenview": ("Gwenview", None),
    "eog": ("Eye of GNOME", None),
    "feh": ("feh", None),
    "shotwell": ("Shotwell", None),
    "digikam": ("digiKam", None),
    # Browsers
    "brave": ("Brave Browser", None),
    "chrome": ("Google Chrome", None),
    "chromium": ("Chromium", None),
    "firefox": ("Firefox", None),
    "opera": ("Opera", None),
    "vivaldi": ("Vivaldi", None),
    "epiphany": ("GNOME Web (Epiphany)", None),
    "falkon": ("Falkon", None),
    "konqueror": ("Konqueror", None),
    "microsoft-edge": ("Microsoft Edge", None),
    "librewolf": ("LibreWolf", None),
    # Office / Documents
    "libreoffice": ("LibreOffice", None),
    "libreoffice-writer": ("LibreOffice Writer", None),
    "libreoffice-calc": ("LibreOffice Calc", None),
    "libreoffice-impress": ("LibreOffice Impress", None),
    "okular": ("Okular", None),
    "evince": ("Evince (Document Viewer)", None),
    "xpdf": ("Xpdf", None),
    "zathura": ("Zathura", None),
    "obsidian": ("Obsidian", None),
    "typora": ("Typora", None),
    "joplin": ("Joplin", None),
    # Archivers
    "ark": ("Ark", None),
    "file-roller": ("File Roller", None),
    "xarchiver": ("Xarchiver", None),
    "engrampa": ("Engrampa", None),
    "peazip": ("PeaZip", None),
    # Development
    "meld": ("Meld", None),
    "dbeaver": ("DBeaver", None),
    # Default System Handler
    "xdg-open": ("Default System Handler", None),
}

CODE_EDITOR_MIME_TYPES: list[str] = [
    "text/*",
    "application/json",
    "application/xml",
    "application/javascript",
    "application/x-shellscript",
    "application/toml",
    "application/x-yaml",
    "application/x-code-workspace",
]

IMAGE_VIEWER_MIME_TYPES: list[str] = ["image/*"]
MEDIA_PLAYER_MIME_TYPES: list[str] = ["video/*", "audio/*"]
AUDIO_PLAYER_MIME_TYPES: list[str] = ["audio/*"]
PDF_VIEWER_MIME_TYPES: list[str] = [
    "application/pdf",
    "application/postscript",
    "application/epub+zip",
]
ARCHIVE_MANAGER_MIME_TYPES: list[str] = [
    "application/zip",
    "application/x-tar",
    "application/gzip",
    "application/x-7z-compressed",
    "application/vnd.rar",
    "application/x-xz",
    "application/x-bzip2",
]
FILE_MANAGER_MIME_TYPES: list[str] = ["inode/directory"]

_CODE_EDITOR_EXES = {
    "code",
    "code-insiders",
    "code-oss",
    "codium",
    "vscodium",
    "subl",
    "zed",
    "kate",
    "kwrite",
    "micro",
    "nano",
    "vim",
    "nvim",
    "gedit",
    "geany",
    "emacs",
    "atom",
    "pycharm",
    "clion",
    "idea",
    "android-studio",
    "qtcreator",
    "gnome-text-editor",
    "featherpad",
    "leafpad",
    "xed",
    "marktext",
    "obsidian",
    "typora",
    "meld",
}
_IMAGE_VIEWER_EXES = {
    "gimp",
    "inkscape",
    "krita",
    "gwenview",
    "eog",
    "feh",
    "shotwell",
    "digikam",
}
_MEDIA_PLAYER_EXES = {"vlc", "mpv", "mplayer", "kdenlive", "shotcut"}
_AUDIO_PLAYER_EXES = {
    "audacious",
    "audacity",
    "clementine",
    "rhythmbox",
    "elisa",
}
_PDF_VIEWER_EXES = {"okular", "evince", "xpdf", "zathura"}
_ARCHIVE_EXES = {"ark", "file-roller", "xarchiver", "engrampa", "peazip"}
_FILE_MANAGER_EXES = {
    "dolphin",
    "nemo",
    "nautilus",
    "thunar",
    "pcmanfm",
    "pcmanfm-qt",
    "krusader",
    "ranger",
    "nnn",
    "spacefm",
    "caja",
}


def _default_mimes_for_command(command: str) -> list[str] | None:
    try:
        parts = shlex.split(command.strip())
    except ValueError:
        return None
    if not parts:
        return None
    exe = Path(parts[0]).name.lower()
    if exe in _CODE_EDITOR_EXES:
        return list(CODE_EDITOR_MIME_TYPES)
    if exe in _IMAGE_VIEWER_EXES:
        return list(IMAGE_VIEWER_MIME_TYPES)
    if exe in _MEDIA_PLAYER_EXES:
        return list(MEDIA_PLAYER_MIME_TYPES)
    if exe in _AUDIO_PLAYER_EXES:
        return list(AUDIO_PLAYER_MIME_TYPES)
    if exe in _PDF_VIEWER_EXES:
        return list(PDF_VIEWER_MIME_TYPES)
    if exe in _ARCHIVE_EXES:
        return list(ARCHIVE_MANAGER_MIME_TYPES)
    if exe in _FILE_MANAGER_EXES:
        return list(FILE_MANAGER_MIME_TYPES)
    return None


# Return the path to the widget's apps.json file, creating its parent dir.
def apps_config_path() -> Path:
    return widget_config_dir() / "apps.json"


# Return the default list of applications for apps.json.
def default_open_with_apps() -> list[dict[str, Any]]:
    return [
        {
            "name": "Default System Handler",
            "command": "/usr/bin/xdg-open",
            "supports_directories": True,
            "mime_types": ["*/*"],
        },
        {
            "name": "Kate",
            "command": "/usr/bin/kate",
            "mime_types": list(CODE_EDITOR_MIME_TYPES),
        },
        {
            "name": "VSCode",
            "command": "/usr/bin/code -r",
            "supports_directories": True,
            "mime_types": list(CODE_EDITOR_MIME_TYPES),
        },
    ]


# Ensure apps.json exists and is populated if missing or empty.
def ensure_apps_config() -> Path:
    path = apps_config_path()
    if not path.exists() or path.stat().st_size == 0:
        write_open_with_apps(default_open_with_apps())
    return path


# Write the given application list atomically to apps.json under "apps".
def write_open_with_apps(apps: list[dict[str, Any]]) -> None:
    write_json_atomic(apps_config_path(), {"apps": apps})


def read_open_with_apps() -> list[dict[str, Any]]:
    """Read registered applications from apps.json without deleting it."""
    data, ok = read_json_file(apps_config_path())
    if not ok:
        return []

    if isinstance(data, dict) and isinstance(data.get("apps"), list):
        return [item for item in data["apps"] if isinstance(item, dict)]
    if isinstance(data, list):
        return [item for item in data if isinstance(item, dict)]
    return []


def command_from_executable(executable_path: Path) -> str:
    """Build a command string with default flags for known executables."""
    executable = str(executable_path)
    exe_name = executable_path.name

    if exe_name in get_vscode_commands():
        args = VSCODE_REGISTRY.get(exe_name, {}).get("default_args", [])
        return f"{executable} {' '.join(args)}".strip()

    app_info = GENERIC_KNOWN_APPS.get(exe_name)
    if app_info and app_info[1]:
        return f"{executable} {app_info[1]}"

    return executable


def display_name_from_executable(executable_path: Path) -> str:
    """Return a human-friendly display name for an executable path."""
    exe_name = executable_path.name

    if exe_name in get_vscode_commands():
        return str(VSCODE_REGISTRY.get(exe_name, {}).get("label", exe_name))

    app_info = GENERIC_KNOWN_APPS.get(exe_name)
    return app_info[0] if app_info else exe_name


def _is_valid_command(parts: list[str]) -> bool:
    if not parts:
        return False
    binary = parts[0]
    if Path(binary).is_absolute() and Path(binary).exists():
        return True
    return shutil.which(binary) is not None


def _default_open_command() -> list[str]:
    return [shutil.which("xdg-open") or "/usr/bin/xdg-open"]


def _resolve_from_apps_config(app_lower: str) -> list[str] | None:
    for entry in read_open_with_apps():
        entry_name = str(entry.get("name", "")).strip().lower()
        entry_cmd = str(entry.get("command", "")).strip()
        if not entry_cmd:
            continue
        if app_lower in {entry_name, entry_cmd.lower()}:
            parts = shlex.split(entry_cmd)
            if _is_valid_command(parts):
                return parts
    return None


def resolve_app_command(app: str) -> list[str]:
    """Resolve an app name, alias, or command string into an argv list."""
    app = app.strip()
    if not app or app.lower() in {"default", "xdg-open"}:
        return _default_open_command()

    lower = app.lower()
    configured = _resolve_from_apps_config(lower)
    if configured:
        return configured

    app_id_to_command = get_vscode_commands()
    if lower in app_id_to_command:
        command = list(app_id_to_command[lower])
        if _is_valid_command(command):
            return command

    parts = shlex.split(app)
    if _is_valid_command(parts):
        return parts

    log.warning(
        f"Could not resolve requested application '{app}'; "
        "falling back to xdg-open."
    )
    return _default_open_command()


EXTRA_MIME_TYPES: dict[str, str] = {
    ".md": "text/markdown",
    ".markdown": "text/markdown",
    ".qml": "text/plain",
    ".toml": "text/plain",
    ".yaml": "text/yaml",
    ".yml": "text/yaml",
    ".ts": "text/plain",
    ".tsx": "text/plain",
}


# Determine the MIME type of a file path using stdlib + code extensions.
def get_mime_type(path: str) -> str | None:
    mime_type, _ = mimetypes.guess_type(path)
    if mime_type:
        return mime_type
    return EXTRA_MIME_TYPES.get(Path(path).suffix.lower())


def _effective_mime_types(app: dict[str, Any]) -> list[str] | None:
    mime_types = app.get("mime_types")
    command = str(app.get("command", ""))
    if isinstance(mime_types, list) and mime_types:
        # Narrow legacy VS Code default ["text/*", "application/*"] so it no
        # longer matches PDFs, archives, or Office documents.
        if mime_types == ["text/*", "application/*"]:
            inferred = _default_mimes_for_command(command)
            if inferred:
                return inferred
        return mime_types
    return _default_mimes_for_command(command)


def supports_mime_type(app: dict[str, Any], mime_type: str | None) -> bool:
    """Return True if an app entry supports the given MIME type."""
    mime_types = _effective_mime_types(app)
    if not mime_types:
        return True
    if "*/*" in mime_types:
        return True
    if not mime_type:
        return True

    for supported in mime_types:
        if not isinstance(supported, str):
            continue
        if supported.endswith("/*") and mime_type.startswith(supported[:-1]):
            return True
        if supported == mime_type:
            return True
    return False


def app_supports_path(app: dict[str, Any], target_path: Path) -> bool:
    """Check whether an app configuration is compatible with target_path."""
    if target_path.is_dir():
        if "supports_directories" in app:
            return bool(app["supports_directories"])
        mime_types = _effective_mime_types(app)
        if mime_types:
            return "*/*" in mime_types or "inode/directory" in mime_types
        return True

    mime_types = _effective_mime_types(app)
    if not mime_types:
        if app.get("supports_directories") is True and "mime_types" not in app:
            return False
        return True
    return supports_mime_type(app, get_mime_type(str(target_path)))


def list_apps_for_path(target_path: str | None = None) -> list[dict[str, Any]]:
    """List apps filtered by compatibility and sorted by usage frequency."""
    ensure_apps_config()
    apps = read_open_with_apps() or default_open_with_apps()
    if not target_path:
        return apps

    expanded = Path(target_path).expanduser()
    compatible = [app for app in apps if app_supports_path(app, expanded)]
    return sort_apps_by_usage(compatible, str(expanded))


def _find_configured_app(app: str) -> dict[str, Any] | None:
    app_lower = app.strip().lower()
    for entry in read_open_with_apps():
        entry_name = str(entry.get("name", "")).strip().lower()
        entry_cmd = str(entry.get("command", "")).strip().lower()
        if app_lower in {entry_name, entry_cmd}:
            return entry
    return None


def _is_vscode_command(app: str, command: list[str]) -> bool:
    vscode_cmds = get_vscode_commands()
    if app.strip().lower() in vscode_cmds:
        return True
    if command:
        return Path(command[0]).name.lower() in vscode_cmds
    return False


def open_path(path: str, app: str) -> dict[str, Any]:
    """Validate target existence and launch it with the requested app."""
    target_path, validation_error = validate_safe_target_path(path)
    if validation_error or target_path is None:
        msg = validation_error or "No path provided."
        log.warning(msg)
        return {"ok": False, "error": msg}

    if not target_path.exists():
        msg = f"Item no longer exists: {target_path}"
        log.warning(msg)
        return {"ok": False, "error": msg, "missing": True}

    configured_app = _find_configured_app(app)
    if configured_app and not app_supports_path(configured_app, target_path):
        app_label = configured_app.get("name", app)
        msg = f"Application '{app_label}' does not support this item type."
        log.warning(msg)
        return {"ok": False, "error": msg}

    target = str(target_path)
    command = list(resolve_app_command(app))

    # Open VS Code projects/folders in a new window rather than reusing.
    if _is_vscode_command(app, command) and target_path.is_dir():
        if "-r" in command:
            command.remove("-r")
        if "--new-window" not in command:
            command.append("--new-window")

    if is_terminal_app(configured_app, command):
        configured_term = load_config().get("terminal") or None
        term_res = open_terminal(
            target,
            exec_command=[*command, target],
            configured_terminal=configured_term,
        )
        if term_res.get("ok"):
            record_app_usage(target, app)
        return term_res

    command.append(target)

    try:
        log.info(f"Opening '{target}' with {app}")
        subprocess.Popen(
            command,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
        )
        record_app_usage(target, app)
        return {"ok": True, "command": command}
    except OSError as exc:
        log.error(f"Could not open '{target}' with {app}: {exc}")
        return {"ok": False, "error": str(exc), "command": command}


def open_containing_folder(path: str) -> dict[str, Any]:
    """Open the target folder, or the parent folder when given a file."""
    target_path, validation_error = validate_safe_target_path(path)
    if validation_error or target_path is None:
        return {"ok": False, "error": validation_error or "No path provided."}

    if not target_path.exists():
        msg = f"Item no longer exists: {target_path}"
        log.warning(msg)
        return {"ok": False, "error": msg, "missing": True}

    folder = target_path if target_path.is_dir() else target_path.parent
    return open_path(str(folder), "default")


def _parse_desktop_file(
    desktop_path: Path, custom_name: str | None
) -> tuple[str, str, bool, list[str]]:
    exec_line = ""
    desktop_name = ""
    is_terminal = False
    mime_types: list[str] = []
    in_desktop_entry = False

    with open(desktop_path, "r", encoding="utf-8") as handle:
        for raw_line in handle:
            line = raw_line.strip()
            if line.startswith("["):
                in_desktop_entry = line == "[Desktop Entry]"
                continue
            if not in_desktop_entry and (exec_line or desktop_name):
                continue
            if line.startswith("Exec=") and not exec_line:
                exec_line = line[5:].strip()
            elif line.startswith("Name=") and not desktop_name:
                desktop_name = line[5:].strip()
            elif line.startswith("Terminal="):
                is_terminal = line[9:].strip().lower() == "true"
            elif line.startswith("MimeType=") and not mime_types:
                raw_mimes = line[9:].strip()
                mime_types = [
                    m.strip() for m in raw_mimes.split(";") if m.strip()
                ]

    if not exec_line:
        raise ValueError("Invalid .desktop file: Exec line missing.")

    clean_args = [
        part for part in shlex.split(exec_line) if not part.startswith("%")
    ]
    if not clean_args:
        raise ValueError("Could not parse a valid command from .desktop file.")

    resolved_exe = shutil.which(clean_args[0])
    if not resolved_exe:
        exe_candidate = Path(clean_args[0])
        if exe_candidate.is_file() and os.access(exe_candidate, os.X_OK):
            resolved_exe = str(exe_candidate)

    if not resolved_exe:
        raise ValueError(
            f"Application binary '{clean_args[0]}' not found in system PATH."
        )

    command_str = " ".join([resolved_exe] + clean_args[1:])
    app_name = (
        custom_name
        or desktop_name
        or display_name_from_executable(Path(resolved_exe))
    )
    if not mime_types:
        mime_types = _default_mimes_for_command(command_str) or []
    return app_name, command_str, is_terminal, mime_types


def add_open_with_app(
    executable: str, name: str | None = None
) -> dict[str, Any]:
    """Validate an executable or .desktop file and persist it in apps.json."""
    executable_path = Path(executable).expanduser()

    if not executable_path.exists():
        msg = f"Executable not found: {executable_path}"
        log.warning(msg)
        return {"ok": False, "error": msg}

    if not executable_path.is_file():
        msg = f"The path is not a file: {executable_path}"
        log.warning(msg)
        return {"ok": False, "error": msg}

    custom_name = (
        name.strip() if isinstance(name, str) and name.strip() else None
    )

    is_terminal = False
    mime_types: list[str] = []
    if executable_path.suffix == ".desktop":
        try:
            app_name, final_command, is_terminal, mime_types = (
                _parse_desktop_file(executable_path, custom_name)
            )
        except (OSError, ValueError) as exc:
            msg = f"Failed to parse .desktop file: {exc}"
            log.warning(f"{msg} ({executable_path})")
            return {"ok": False, "error": msg}
    else:
        if not os.access(executable_path, os.X_OK):
            msg = (
                f"The file does not have execute permission: "
                f"{executable_path}"
            )
            log.warning(msg)
            return {"ok": False, "error": msg}

        final_command = command_from_executable(executable_path)
        app_name = custom_name or display_name_from_executable(executable_path)
        is_terminal = is_terminal_app(None, [str(executable_path)])
        mime_types = _default_mimes_for_command(final_command) or []

    ensure_apps_config()
    apps = read_open_with_apps() or default_open_with_apps()

    for existing in apps:
        if existing.get("command") == final_command:
            return {
                "ok": True,
                "name": existing.get("name", app_name),
                "command": final_command,
                "apps": apps,
                "alreadyExists": True,
            }

    entry: dict[str, Any] = {"name": app_name, "command": final_command}
    if is_terminal:
        entry["terminal"] = True
    if mime_types:
        entry["mime_types"] = mime_types
        if "inode/directory" in mime_types:
            entry["supports_directories"] = True
    apps.append(entry)
    write_open_with_apps(apps)

    log.info(
        f"Registered application '{app_name}' with command: '{final_command}'"
    )
    return {
        "ok": True,
        "name": app_name,
        "command": final_command,
        "apps": apps,
    }
