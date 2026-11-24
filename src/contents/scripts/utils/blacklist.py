#!/usr/bin/env python3

"""System and user-configured path blacklisting."""

import os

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


def is_path_blacklisted(
    target_path: str,
    excluded_directories: list[str] | None = None,
) -> bool:
    """Return True if a path is a system location or user-excluded dir."""
    if not target_path:
        return True

    normalized = _normalize_path(target_path)
    home_dir = _normalize_path("~")

    if normalized in BLACKLIST_EXACT or normalized == home_dir:
        return True

    if normalized.startswith(BLACKLIST_PREFIXES):
        return True

    if not excluded_directories:
        return False

    for raw_dir in excluded_directories:
        if not isinstance(raw_dir, str) or not raw_dir.strip():
            continue
        excluded = _normalize_path(raw_dir.strip())
        if normalized == excluded or normalized.startswith(excluded + os.sep):
            return True

    return False
