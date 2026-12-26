#!/usr/bin/env python3

"""Unified application catalog and MIME category defaults for Open With.

Maps known Linux executables to a single metadata tuple:
``(display_name, default_args, mime_group)``.
"""

from pathlib import Path
import shlex

from vscode_logic.vscode_registry import get_vscode_commands

AppSpec = tuple[str, str | None, str | None]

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

MIME_GROUPS: dict[str, list[str]] = {
    "code": CODE_EDITOR_MIME_TYPES,
    "image": IMAGE_VIEWER_MIME_TYPES,
    "media": MEDIA_PLAYER_MIME_TYPES,
    "audio": AUDIO_PLAYER_MIME_TYPES,
    "pdf": PDF_VIEWER_MIME_TYPES,
    "archive": ARCHIVE_MANAGER_MIME_TYPES,
    "file_manager": FILE_MANAGER_MIME_TYPES,
}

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

# Single source of truth: exe -> (display_name, default_args, mime_group)
APP_CATALOG: dict[str, AppSpec] = {
    # Text Editors / IDEs
    "subl": ("Sublime Text", None, "code"),
    "zed": ("Zed", None, "code"),
    "kate": ("Kate", None, "code"),
    "kwrite": ("KWrite", None, "code"),
    "micro": ("Micro", None, "code"),
    "nano": ("Nano", None, "code"),
    "vim": ("Vim", None, "code"),
    "nvim": ("Neovim", None, "code"),
    "notepad++": ("Notepad++", None, "code"),
    "notepad": ("Notepad", None, "code"),
    "marktext": ("MarkText", None, "code"),
    "code": ("Visual Studio Code", None, "code"),
    "code-insiders": ("VSCode Insiders", None, "code"),
    "code-oss": ("VSCode OSS", None, "code"),
    "codium": ("VSCodium", None, "code"),
    "vscodium": ("VSCodium", None, "code"),
    "gedit": ("Text Editor (GEdit)", None, "code"),
    "geany": ("Geany", None, "code"),
    "emacs": ("Emacs", None, "code"),
    "atom": ("Atom", None, "code"),
    "pycharm": ("PyCharm", None, "code"),
    "clion": ("CLion", None, "code"),
    "idea": ("IntelliJ IDEA", None, "code"),
    "android-studio": ("Android Studio", None, "code"),
    "qtcreator": ("Qt Creator", None, "code"),
    "gnome-text-editor": ("Text Editor (GNOME)", None, "code"),
    "featherpad": ("FeatherPad", None, "code"),
    "leafpad": ("Leafpad", None, "code"),
    "xed": ("Xed", None, "code"),
    # File Managers
    "dolphin": ("Dolphin", None, "file_manager"),
    "nemo": ("Nemo", None, "file_manager"),
    "nautilus": ("Nautilus", None, "file_manager"),
    "thunar": ("Thunar", None, "file_manager"),
    "pcmanfm": ("PCManFM", None, "file_manager"),
    "pcmanfm-qt": ("PCManFM-Qt", None, "file_manager"),
    "krusader": ("Krusader", None, "file_manager"),
    "ranger": ("Ranger", None, "file_manager"),
    "nnn": ("nnn", None, "file_manager"),
    "spacefm": ("SpaceFM", None, "file_manager"),
    "caja": ("Caja", None, "file_manager"),
    # Multimedia & Graphics
    "vlc": ("VLC Media Player", None, "media"),
    "mpv": ("mpv", None, "media"),
    "mplayer": ("MPlayer", None, "media"),
    "kdenlive": ("Kdenlive", None, "media"),
    "shotcut": ("Shotcut", None, "media"),
    "audacious": ("Audacious", None, "audio"),
    "audacity": ("Audacity", None, "audio"),
    "clementine": ("Clementine", None, "audio"),
    "rhythmbox": ("Rhythmbox", None, "audio"),
    "elisa": ("Elisa", None, "audio"),
    "gimp": ("GIMP", None, "image"),
    "inkscape": ("Inkscape", None, "image"),
    "krita": ("Krita", None, "image"),
    "blender": ("Blender", None, None),
    "gwenview": ("Gwenview", None, "image"),
    "eog": ("Eye of GNOME", None, "image"),
    "feh": ("feh", None, "image"),
    "shotwell": ("Shotwell", None, "image"),
    "digikam": ("digiKam", None, "image"),
    # Browsers
    "brave": ("Brave Browser", None, None),
    "chrome": ("Google Chrome", None, None),
    "chromium": ("Chromium", None, None),
    "firefox": ("Firefox", None, None),
    "opera": ("Opera", None, None),
    "vivaldi": ("Vivaldi", None, None),
    "epiphany": ("GNOME Web (Epiphany)", None, None),
    "falkon": ("Falkon", None, None),
    "konqueror": ("Konqueror", None, None),
    "microsoft-edge": ("Microsoft Edge", None, None),
    "librewolf": ("LibreWolf", None, None),
    # Office / Documents
    "libreoffice": ("LibreOffice", None, None),
    "libreoffice-writer": ("LibreOffice Writer", None, None),
    "libreoffice-calc": ("LibreOffice Calc", None, None),
    "libreoffice-impress": ("LibreOffice Impress", None, None),
    "okular": ("Okular", None, "pdf"),
    "evince": ("Evince (Document Viewer)", None, "pdf"),
    "xpdf": ("Xpdf", None, "pdf"),
    "zathura": ("Zathura", None, "pdf"),
    "obsidian": ("Obsidian", None, "code"),
    "typora": ("Typora", None, "code"),
    "joplin": ("Joplin", None, None),
    # Archivers
    "ark": ("Ark", None, "archive"),
    "file-roller": ("File Roller", None, "archive"),
    "xarchiver": ("Xarchiver", None, "archive"),
    "engrampa": ("Engrampa", None, "archive"),
    "peazip": ("PeaZip", None, "archive"),
    # Development
    "meld": ("Meld", None, "code"),
    "dbeaver": ("DBeaver", None, None),
    # Default System Handler
    "xdg-open": ("Default System Handler", None, None),
}

# Backwards-compatible view mapping executable -> (display_name, default_args).
GENERIC_KNOWN_APPS: dict[str, tuple[str, str | None]] = {
    exe: (spec[0], spec[1]) for exe, spec in APP_CATALOG.items()
}


def default_mimes_for_command(command: str) -> list[str] | None:
    """Return default supported MIME patterns inferred from a command."""
    try:
        parts = shlex.split(command.strip())
    except ValueError:
        return None
    if not parts:
        return None
    exe = Path(parts[0]).name.lower()
    spec = APP_CATALOG.get(exe)
    if spec and spec[2] in MIME_GROUPS:
        return list(MIME_GROUPS[spec[2]])
    if exe in get_vscode_commands():
        return list(CODE_EDITOR_MIME_TYPES)
    return None
