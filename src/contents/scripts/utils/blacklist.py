#!/usr/bin/env python3

"""System and user-configured path and extension blacklisting."""

import os
from pathlib import Path
from typing import Any

BLACKLIST_EXACT = {
    "/",
    "/home",
    "/run",
    "/run/media",
    "/media",
    "/mnt",
}

BLACKLIST_PREFIXES = (
    "/tmp/",
    "/proc/",
    "/sys/",
    "/dev/",
)


def _normalize_path(path: str) -> str:
    return os.path.abspath(os.path.normpath(os.path.expanduser(path)))


def normalize_excluded_extensions(raw_extensions: Any) -> list[str]:
    """Normalize user-configured file extensions to lowercase '.ext' form."""
    if not isinstance(raw_extensions, list):
        return []
    seen: set[str] = set()
    normalized: list[str] = []
    for entry in raw_extensions:
        if not isinstance(entry, str):
            continue
        cleaned = entry.strip().lower()
        if not cleaned:
            continue
        if cleaned.startswith("*."):
            cleaned = cleaned[1:]
        elif not cleaned.startswith("."):
            cleaned = f".{cleaned}"
        if cleaned == "." or cleaned in seen:
            continue
        seen.add(cleaned)
        normalized.append(cleaned)
    return normalized


def is_extension_excluded(
    target_path: str,
    excluded_extensions: list[str] | None = None,
) -> bool:
    """Return True if a non-directory path matches an excluded extension."""
    if not target_path or not excluded_extensions:
        return False
    normalized = _normalize_path(target_path)
    if os.path.isdir(normalized):
        return False
    ext_set = set(normalize_excluded_extensions(excluded_extensions))
    suffix = Path(normalized).suffix.lower()
    return bool(suffix and suffix in ext_set)


def is_path_blacklisted(
    target_path: str,
    excluded_directories: list[str] | None = None,
    excluded_extensions: list[str] | None = None,
) -> bool:
    """Return True if a path is a system location or user-excluded target."""
    if not target_path:
        return True

    normalized = _normalize_path(target_path)
    home_dir = _normalize_path("~")

    if normalized in BLACKLIST_EXACT or normalized == home_dir:
        return True

    if normalized.startswith(BLACKLIST_PREFIXES):
        return True

    if excluded_directories:
        for raw_dir in excluded_directories:
            if not isinstance(raw_dir, str) or not raw_dir.strip():
                continue
            excluded = _normalize_path(raw_dir.strip())
            if normalized == excluded or normalized.startswith(
                excluded + os.sep
            ):
                return True

    if is_extension_excluded(normalized, excluded_extensions):
        return True

    return False
