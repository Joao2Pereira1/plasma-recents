#!/usr/bin/env python3

"""Disk snapshot cache indexed by source file mtime, size, and inode."""

import hashlib
import json
from pathlib import Path
import time
from typing import Any

from utils.storage import widget_cache_dir, write_json_atomic

SNAPSHOT_SCHEMA_VERSION = 1
SNAPSHOT_MAX_AGE_SECONDS = 300


# Return the path to the disk snapshot cache file.
def snapshot_cache_path() -> Path:
    return widget_cache_dir() / "snapshot.json"


def _stat_signature(path: Path) -> list[int] | None:
    try:
        stat_res = path.stat()
    except OSError:
        return None
    return [
        int(stat_res.st_mtime_ns),
        int(stat_res.st_size),
        int(stat_res.st_ino),
    ]


def compute_sources_fingerprint(
    paths: list[Path],
    params: dict[str, Any],
) -> str:
    """Compute a deterministic digest from source file stats and parameters."""
    entries: list[list[Any]] = []
    seen: set[str] = set()
    for raw_path in paths:
        key = str(raw_path)
        if key in seen:
            continue
        seen.add(key)
        entries.append([key, _stat_signature(raw_path)])
    entries.sort(key=lambda pair: pair[0])

    fingerprint_input = {
        "schema": SNAPSHOT_SCHEMA_VERSION,
        "params": params,
        "sources": entries,
    }
    encoded = json.dumps(
        fingerprint_input, sort_keys=True, separators=(",", ":")
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def load_cached_snapshot(
    fingerprint: str,
    now: float | None = None,
    cache_path: Path | None = None,
) -> dict[str, Any] | None:
    """Return cached payload if fingerprint matches and cache is fresh."""
    target = cache_path if cache_path is not None else snapshot_cache_path()
    if not target.is_file():
        return None
    try:
        with open(target, "r", encoding="utf-8") as handle:
            raw = json.load(handle)
    except (OSError, json.JSONDecodeError):
        return None

    if not isinstance(raw, dict):
        return None
    if raw.get("schema") != SNAPSHOT_SCHEMA_VERSION:
        return None
    if raw.get("fingerprint") != fingerprint:
        return None

    timestamp = raw.get("timestamp")
    payload = raw.get("payload")
    if not isinstance(timestamp, (int, float)) or not isinstance(
        payload, dict
    ):
        return None

    current_time = now if now is not None else time.time()
    if current_time - float(timestamp) > SNAPSHOT_MAX_AGE_SECONDS:
        return None
    return payload


def save_cached_snapshot(
    fingerprint: str,
    payload: dict[str, Any],
    now: float | None = None,
    cache_path: Path | None = None,
) -> bool:
    """Persist a snapshot payload atomically under its source fingerprint."""
    target = cache_path if cache_path is not None else snapshot_cache_path()
    record = {
        "schema": SNAPSHOT_SCHEMA_VERSION,
        "fingerprint": fingerprint,
        "timestamp": int(now if now is not None else time.time()),
        "payload": payload,
    }
    return write_json_atomic(target, record)
