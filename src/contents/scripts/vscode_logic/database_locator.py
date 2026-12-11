#!/usr/bin/env python3

"""Locates VS Code state.vscdb database candidates on disk.

Combines three discovery routes in priority order:
- explicit override: VSCODE_RECENTS_DB environment variable
- per-variant paths: product.json sharedDataFolderName and known fallbacks
- generic scan: cached filesystem sweep for any other state.vscdb
"""

import json
import os
import shutil
import time
from pathlib import Path
from typing import Any

from logger import log
from utils.storage import (
    read_json_file,
    widget_cache_dir,
    write_json_atomic,
    xdg_cache_home,
    xdg_config_home,
    xdg_data_home,
)
from vscode_logic.vscode_registry import get_vscode_variants

CODE_VARIANTS: list[dict[str, Any]] = get_vscode_variants()
CACHE_TTL_SECONDS = 3600


# Return the cache file path for discovered VS Code databases.
def cache_file_path() -> Path:
    return widget_cache_dir() / "vscode_installs_cache.json"


def _dedupe_paths(paths: list[Path]) -> list[Path]:
    seen: set[Path] = set()
    out: list[Path] = []
    for path in paths:
        expanded = path.expanduser()
        if expanded in seen:
            continue
        seen.add(expanded)
        out.append(expanded)
    return out


def _dedupe_candidates(
    candidates: list[tuple[str, Path]],
) -> list[tuple[str, Path]]:
    seen: set[Path] = set()
    out: list[tuple[str, Path]] = []
    for label, path in candidates:
        expanded = path.expanduser()
        if expanded in seen:
            continue
        seen.add(expanded)
        out.append((label, expanded))
    return out


def candidate_product_json_paths(
    command: str, extra_paths: list[str]
) -> list[Path]:
    """Find existing product.json candidates for a VS Code installation."""
    candidates: list[Path] = []
    executable = shutil.which(command)

    if executable:
        exe = Path(executable).resolve()
        for base in (exe.parent, exe.parent.parent, exe.parent.parent.parent):
            candidates.extend(
                [
                    base / "product.json",
                    base / "resources" / "app" / "product.json",
                    base / "lib" / command / "product.json",
                    base
                    / "share"
                    / command
                    / "resources"
                    / "app"
                    / "product.json",
                ]
            )

    candidates.extend(Path(path) for path in extra_paths)
    return [p for p in _dedupe_paths(candidates) if p.is_file()]


def read_product_json(path: Path) -> dict[str, Any]:
    """Read and parse a product.json file, returning {} on failure."""
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        log.warning(f"Failed to read product.json at '{path}': {exc}")
        return {}


def shared_db_from_product_json(
    product_path: Path, fallback_label: str
) -> tuple[str, Path] | None:
    """Resolve state.vscdb from product.json's sharedDataFolderName."""
    product = read_product_json(product_path)
    product_label = (
        product.get("nameLong") or product.get("nameShort") or fallback_label
    )
    shared_dir = product.get("sharedDataFolderName")

    if not isinstance(shared_dir, str) or not shared_dir:
        return None

    return (
        f"{product_label} shared",
        Path.home() / shared_dir / "sharedStorage" / "state.vscdb",
    )


def _load_cached_dbs(
    now: float | None = None,
) -> list[tuple[str, Path]] | None:
    cache_path = cache_file_path()
    data, ok = read_json_file(cache_path)
    if not ok or not isinstance(data, dict):
        return None

    timestamp = data.get("timestamp")
    databases = data.get("databases")
    if not isinstance(timestamp, (int, float)) or not isinstance(
        databases, list
    ):
        return None

    current_time = now if now is not None else time.time()
    if current_time - float(timestamp) > CACHE_TTL_SECONDS:
        return None

    cached: list[tuple[str, Path]] = []
    for entry in databases:
        if not isinstance(entry, dict):
            continue
        raw_path = entry.get("path")
        label = str(entry.get("label") or "discovered")
        if isinstance(raw_path, str) and raw_path:
            db_path = Path(raw_path).expanduser()
            if db_path.exists():
                cached.append((label, db_path))
    return cached


def _save_cached_dbs(found: list[tuple[str, Path]]) -> None:
    payload = {
        "timestamp": int(time.time()),
        "databases": [
            {"label": label, "path": str(path)} for label, path in found
        ],
    }
    write_json_atomic(cache_file_path(), payload)


def _scan_filesystem_dbs() -> list[tuple[str, Path]]:
    roots = [
        xdg_config_home(),
        xdg_data_home(),
        Path.home() / ".var" / "app",
        Path.home() / ".vscode-shared",
        Path.home() / ".vscode-insiders-shared",
        Path.home() / ".vscode-oss-shared",
        Path.home() / ".vscodium-shared",
    ]

    found: list[tuple[str, Path]] = []
    for root in roots:
        if not root.exists():
            continue
        try:
            for db in root.rglob("state.vscdb"):
                db_str = str(db)
                if (
                    "Code" in db_str
                    or "vscode" in db_str.lower()
                    or "codium" in db_str.lower()
                ):
                    found.append(("discovered", db))
        except (PermissionError, OSError) as exc:
            log.warning(
                f"Permission or I/O error scanning directory '{root}': {exc}"
            )
            continue
    return found


def discovered_state_dbs(
    force_refresh: bool = False,
) -> list[tuple[str, Path]]:
    """Return discovered state.vscdb paths, using cache unless expired."""
    if not force_refresh:
        cached = _load_cached_dbs()
        if cached is not None:
            return cached

    found = _scan_filesystem_dbs()
    _save_cached_dbs(found)
    return found


def db_candidates(force_refresh: bool = False) -> list[tuple[str, Path]]:
    """Build the ordered list of databases that may contain recent items."""
    candidates: list[tuple[str, Path]] = []
    explicit_db = os.environ.get("VSCODE_RECENTS_DB")

    if explicit_db:
        log.info(
            "Using explicit database override from env: "
            f"{explicit_db}"
        )
        candidates.append(("explicit env", Path(explicit_db).expanduser()))

    for variant in CODE_VARIANTS:
        label = str(variant["label"])
        command = str(variant["command"])
        legacy_dir = str(variant["legacy_dir"])
        default_shared_dir = str(variant["default_shared_dir"])
        product_paths = candidate_product_json_paths(
            command, list(variant["product_paths"])
        )

        for product_path in product_paths:
            resolved = shared_db_from_product_json(product_path, label)
            if resolved:
                candidates.append(resolved)

        candidates.extend(
            [
                (
                    f"{label} shared",
                    Path.home()
                    / default_shared_dir
                    / "sharedStorage"
                    / "state.vscdb",
                ),
                (
                    f"{label} legacy config",
                    xdg_config_home()
                    / legacy_dir
                    / "User"
                    / "globalStorage"
                    / "state.vscdb",
                ),
                (
                    f"{label} legacy data",
                    xdg_data_home()
                    / legacy_dir
                    / "User"
                    / "globalStorage"
                    / "state.vscdb",
                ),
                (
                    f"{label} portable",
                    xdg_data_home()
                    / legacy_dir
                    / "user-data"
                    / "User"
                    / "globalStorage"
                    / "state.vscdb",
                ),
                (
                    f"{label} flatpak config",
                    Path.home()
                    / ".var"
                    / "app"
                    / "com.visualstudio.code"
                    / "config"
                    / legacy_dir
                    / "User"
                    / "globalStorage"
                    / "state.vscdb",
                ),
            ]
        )

    candidates.extend(discovered_state_dbs(force_refresh=force_refresh))
    return _dedupe_candidates(candidates)
