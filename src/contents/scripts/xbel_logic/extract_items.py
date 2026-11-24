#!/usr/bin/env python3

"""Extracts recently opened files and directories from KDE's XBEL history."""

import os
import xml.etree.ElementTree as ET
from datetime import datetime
from typing import Any
from urllib.parse import unquote, urlparse

from logger import log
from utils.blacklist import is_path_blacklisted

MIME_TAG = "{http://www.freedesktop.org/standards/shared-mime-info}mime-type"


def _resolve_xbel_path() -> str:
    data_home = os.environ.get("XDG_DATA_HOME") or "~/.local/share"
    return os.path.join(os.path.expanduser(data_home), "recently-used.xbel")


def _parse_bookmark_timestamp(bookmark: ET.Element) -> int:
    for attr in ("modified", "visited", "added"):
        raw = bookmark.get(attr)
        if not raw:
            continue
        try:
            normalized = raw.replace("Z", "+00:00")
            return int(datetime.fromisoformat(normalized).timestamp())
        except ValueError:
            continue
    return 0


def _is_directory_bookmark(bookmark: ET.Element, href: str) -> bool:
    if href.endswith("/"):
        return True
    mime_elem = bookmark.find(f".//{MIME_TAG}")
    if mime_elem is not None and mime_elem.get("type") == "inode/directory":
        return True
    return False


def _append_dir_item(
    dir_path: str,
    timestamp: int,
    exists: bool,
    limit: int,
    seen_dirs: set[str],
    recent_dirs: list[dict[str, Any]],
    excluded_directories: list[str] | None,
) -> None:
    if (
        dir_path in seen_dirs
        or len(recent_dirs) >= limit
        or is_path_blacklisted(dir_path, excluded_directories)
    ):
        return
    seen_dirs.add(dir_path)
    recent_dirs.append(
        {
            "name": os.path.basename(dir_path) or dir_path,
            "path": dir_path,
            "exists": exists,
            "timestamp": timestamp,
        }
    )


def get_xbel_recent_items(
    limit: int,
    include_missing: bool = False,
    excluded_directories: list[str] | None = None,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Extract recently opened files and directories from KDE's XBEL history.

    Args:
        limit: Maximum number of items to return for each category.
        include_missing: Include entries whose paths no longer exist on disk.
        excluded_directories: Extra directory paths excluded by user config.

    Returns:
        Two lists (recent_files, recent_dirs) of normalized item dicts.
    """
    xbel_path = _resolve_xbel_path()
    recent_files: list[dict[str, Any]] = []
    recent_dirs: list[dict[str, Any]] = []

    if not os.path.exists(xbel_path):
        return recent_files, recent_dirs

    try:
        tree = ET.parse(xbel_path)
        bookmarks = tree.getroot().findall("bookmark")
        # XBEL stores oldest entries first; reverse to inspect newest first.
        bookmarks.reverse()

        seen_files: set[str] = set()
        seen_dirs: set[str] = set()

        for bookmark in bookmarks:
            href = bookmark.get("href")
            if not href or not href.startswith("file://"):
                continue

            absolute_path = unquote(urlparse(href).path)
            if not absolute_path:
                continue

            timestamp = _parse_bookmark_timestamp(bookmark)

            if os.path.isfile(absolute_path):
                if (
                    absolute_path not in seen_files
                    and len(recent_files) < limit
                    and not is_path_blacklisted(
                        absolute_path, excluded_directories
                    )
                ):
                    seen_files.add(absolute_path)
                    recent_files.append(
                        {
                            "name": os.path.basename(absolute_path),
                            "path": absolute_path,
                            "exists": True,
                            "timestamp": timestamp,
                        }
                    )

                parent_dir = os.path.dirname(absolute_path)
                if os.path.isdir(parent_dir):
                    _append_dir_item(
                        parent_dir,
                        timestamp,
                        True,
                        limit,
                        seen_dirs,
                        recent_dirs,
                        excluded_directories,
                    )
            elif os.path.isdir(absolute_path):
                _append_dir_item(
                    absolute_path,
                    timestamp,
                    True,
                    limit,
                    seen_dirs,
                    recent_dirs,
                    excluded_directories,
                )
            elif include_missing:
                if _is_directory_bookmark(bookmark, href):
                    _append_dir_item(
                        absolute_path.rstrip("/") or "/",
                        timestamp,
                        False,
                        limit,
                        seen_dirs,
                        recent_dirs,
                        excluded_directories,
                    )
                elif (
                    absolute_path not in seen_files
                    and len(recent_files) < limit
                    and not is_path_blacklisted(
                        absolute_path, excluded_directories
                    )
                ):
                    seen_files.add(absolute_path)
                    recent_files.append(
                        {
                            "name": os.path.basename(absolute_path),
                            "path": absolute_path,
                            "exists": False,
                            "timestamp": timestamp,
                        }
                    )
            else:
                log.warning(f"Skipping unavailable path: {absolute_path}")

    except (ET.ParseError, OSError) as exc:
        log.warning(f"Failed to parse XBEL file: {exc}")

    return recent_files, recent_dirs
