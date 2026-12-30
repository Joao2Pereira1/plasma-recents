#!/usr/bin/env python3

"""Extracts recently opened files and folders from KDE XBEL & KActivities."""

from datetime import datetime
import os
from typing import Any
from urllib.parse import unquote, urlparse
import xml.etree.ElementTree as ET

from logger import log
from utils.blacklist import is_extension_excluded, is_path_blacklisted
from utils.storage import (
    choose_preferred_path,
    normalize_local_path,
    xdg_data_home,
)
from xbel_logic.kactivities import get_kactivity_recent_items

MIME_TAG = "{http://www.freedesktop.org/standards/shared-mime-info}mime-type"
MAX_XBEL_BYTES = 20 * 1024 * 1024


def _resolve_xbel_path() -> str:
    return str(xdg_data_home() / "recently-used.xbel")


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


def _merge_item(
    buckets: dict[str, dict[str, Any]],
    item: dict[str, Any],
    order_rank: int,
) -> None:
    """Merge an item into canonical-path buckets, deduplicating symlinks."""
    canonical = normalize_local_path(item["path"])
    existing = buckets.get(canonical)
    if existing is None:
        entry = dict(item)
        entry["_rank"] = order_rank
        buckets[canonical] = entry
        return

    preferred_path = choose_preferred_path(existing["path"], item["path"])
    existing["path"] = preferred_path
    existing["name"] = os.path.basename(preferred_path) or preferred_path
    existing["exists"] = bool(existing["exists"] or item["exists"])
    if item["timestamp"] > existing["timestamp"]:
        existing["timestamp"] = item["timestamp"]


def _finalize_bucket(
    buckets: dict[str, dict[str, Any]], limit: int
) -> list[dict[str, Any]]:
    ordered = sorted(
        buckets.values(),
        key=lambda entry: (-int(entry["timestamp"]), int(entry["_rank"])),
    )
    results: list[dict[str, Any]] = []
    for entry in ordered[:limit]:
        clean = {k: v for k, v in entry.items() if k != "_rank"}
        results.append(clean)
    return results


def _read_xbel_candidates(
    include_missing: bool,
    excluded_directories: list[str] | None,
    excluded_extensions: list[str] | None,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    xbel_path = _resolve_xbel_path()
    files: list[dict[str, Any]] = []
    dirs: list[dict[str, Any]] = []

    if not os.path.exists(xbel_path):
        return files, dirs

    try:
        if os.path.getsize(xbel_path) > MAX_XBEL_BYTES:
            log.warning(
                "Skipping XBEL file exceeding %d bytes: %s",
                MAX_XBEL_BYTES,
                xbel_path,
            )
            return files, dirs
        tree = ET.parse(xbel_path)
        bookmarks = tree.getroot().findall("bookmark")
        # Sort by timestamp descending; break ties with later XML position.
        indexed = [
            (_parse_bookmark_timestamp(bm), idx, bm)
            for idx, bm in enumerate(bookmarks)
        ]
        indexed.sort(key=lambda item: (item[0], item[1]), reverse=True)
        skipped_unavailable = 0

        for timestamp, _idx, bookmark in indexed:
            href = bookmark.get("href")
            if not href or not href.startswith("file://"):
                continue

            absolute_path = unquote(urlparse(href).path)
            if not absolute_path:
                continue

            if os.path.isfile(absolute_path):
                if not is_path_blacklisted(
                    absolute_path, excluded_directories
                ) and not is_extension_excluded(
                    absolute_path,
                    excluded_extensions,
                    is_known_file=True,
                ):
                    files.append(
                        {
                            "name": os.path.basename(absolute_path),
                            "path": absolute_path,
                            "exists": True,
                            "timestamp": timestamp,
                        }
                    )
                parent_dir = os.path.dirname(absolute_path)
                if os.path.isdir(parent_dir) and not is_path_blacklisted(
                    parent_dir, excluded_directories
                ):
                    dirs.append(
                        {
                            "name": os.path.basename(parent_dir) or parent_dir,
                            "path": parent_dir,
                            "exists": True,
                            "timestamp": timestamp,
                        }
                    )
            elif os.path.isdir(absolute_path):
                if not is_path_blacklisted(
                    absolute_path, excluded_directories
                ):
                    dirs.append(
                        {
                            "name": (
                                os.path.basename(absolute_path)
                                or absolute_path
                            ),
                            "path": absolute_path,
                            "exists": True,
                            "timestamp": timestamp,
                        }
                    )
            elif include_missing:
                if _is_directory_bookmark(bookmark, href):
                    cleaned_dir = absolute_path.rstrip("/") or "/"
                    if not is_path_blacklisted(
                        cleaned_dir, excluded_directories
                    ):
                        dirs.append(
                            {
                                "name": (
                                    os.path.basename(cleaned_dir)
                                    or cleaned_dir
                                ),
                                "path": cleaned_dir,
                                "exists": False,
                                "timestamp": timestamp,
                            }
                        )
                elif not is_path_blacklisted(
                    absolute_path, excluded_directories
                ) and not is_extension_excluded(
                    absolute_path, excluded_extensions
                ):
                    files.append(
                        {
                            "name": os.path.basename(absolute_path),
                            "path": absolute_path,
                            "exists": False,
                            "timestamp": timestamp,
                        }
                    )
            else:
                skipped_unavailable += 1
                log.debug("Skipping unavailable path: %s", absolute_path)

        if skipped_unavailable > 0:
            log.debug(
                "Skipped %d unavailable XBEL paths.", skipped_unavailable
            )
    except (ET.ParseError, OSError) as exc:
        log.warning("Failed to parse XBEL file: %s", exc)

    return files, dirs


def get_xbel_recent_items(
    limit: int,
    include_missing: bool = False,
    excluded_directories: list[str] | None = None,
    excluded_extensions: list[str] | None = None,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Extract and merge recent files and folders from XBEL & KActivities."""
    xbel_files, xbel_dirs = _read_xbel_candidates(
        include_missing=include_missing,
        excluded_directories=excluded_directories,
        excluded_extensions=excluded_extensions,
    )
    kact_files, kact_dirs = get_kactivity_recent_items(
        limit=limit,
        include_missing=include_missing,
        excluded_directories=excluded_directories,
        excluded_extensions=excluded_extensions,
    )

    file_buckets: dict[str, dict[str, Any]] = {}
    dir_buckets: dict[str, dict[str, Any]] = {}

    for rank, item in enumerate([*xbel_files, *kact_files]):
        _merge_item(file_buckets, item, rank)
    for rank, item in enumerate([*xbel_dirs, *kact_dirs]):
        _merge_item(dir_buckets, item, rank)

    return (
        _finalize_bucket(file_buckets, limit),
        _finalize_bucket(dir_buckets, limit),
    )
