#!/usr/bin/env python3

"""Domain service for payload aggregation, snapshot caching, and note sync."""

from pathlib import Path
from typing import Any

from config_loader import config_path, load_config
from history import (
    apply_aliases,
    apply_favorites,
    apply_notes,
    build_most_used_items,
    history_path,
    load_history,
    set_item_note,
)
from logger import log
from pinned_store import (
    list_pinned_items,
    pinned_files_path,
    update_pinned_meta,
)
from utils.git_info import enrich_items_with_git
from utils.snapshot_cache import (
    compute_sources_fingerprint,
    load_cached_snapshot,
    save_cached_snapshot,
)
from utils.storage import (
    consume_storage_warnings,
    normalize_local_path,
    xdg_data_home,
)
import vscode_logic.database_locator as db_locator
from vscode_logic.extract_items import fetch_vscode_items
from xbel_logic.extract_items import get_xbel_recent_items
from xbel_logic.kactivities import kactivities_db_path


def add_local_file_urls(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Return file items with percent-encoded local URLs for drag-and-drop."""
    result: list[dict[str, Any]] = []
    for item in items:
        item_copy = dict(item)
        path = str(item_copy.get("path", ""))
        kind = str(item_copy.get("kind", "file"))
        if path and kind == "file":
            try:
                item_copy["url"] = (
                    Path(path).expanduser().resolve(strict=False).as_uri()
                )
            except (OSError, RuntimeError, ValueError):
                item_copy["url"] = ""
        result.append(item_copy)
    return result


def attach_pinned_metadata(result: dict[str, Any]) -> dict[str, Any]:
    """Attach persisted aliases and notes to any pinned list in a result."""
    pinned = result.get("pinned")
    if isinstance(pinned, list):
        history = load_history()
        aliases = history.get("aliases", {})
        notes = history.get("notes", {})
        result = dict(result)
        result["pinned"] = apply_notes(
            apply_aliases(pinned, aliases), notes
        )
    return result


def save_universal_note(
    path: str,
    note: str | None = None,
    due_date: str | None = None,
) -> dict[str, Any]:
    """Persist a note/due_date in history.json and sync pinned.json."""
    note_res = set_item_note(path, note=note, due_date=due_date)
    if note_res.get("ok"):
        # Keep legacy pinned.json metadata in sync if the item is pinned.
        sync_res = update_pinned_meta(
            path,
            note=note_res.get("note", ""),
            due_date=note_res.get("due_date", ""),
        )
        if (
            not sync_res.get("ok")
            and sync_res.get("error") != "Item is not in Pinned."
        ):
            log.warning(
                "Failed to sync note to pinned.json for '%s': %s",
                path,
                sync_res.get("error"),
            )
    return note_res


def save_pinned_note(
    path: str,
    note: str | None = None,
    due_date: str | None = None,
) -> dict[str, Any]:
    """Update a pinned item's note/due_date and sync universal history.json."""
    pinned_res = update_pinned_meta(path, note=note, due_date=due_date)
    if pinned_res.get("ok"):
        sync_res = set_item_note(
            path,
            note=pinned_res.get("note", ""),
            due_date=pinned_res.get("due_date", ""),
        )
        if not sync_res.get("ok"):
            log.warning(
                "Failed to sync pinned note to history.json for '%s': %s",
                path,
                sync_res.get("error"),
            )
    return attach_pinned_metadata(pinned_res)


def _merge_legacy_pinned_notes(
    notes: dict[str, dict[str, str]],
    pinned_raw: list[dict[str, Any]],
) -> dict[str, dict[str, str]]:
    """Surface legacy pinned.json notes/deadlines across all tabs."""
    merged = dict(notes)
    for entry in pinned_raw:
        entry_path = str(entry.get("path", ""))
        entry_note = str(entry.get("note", ""))
        entry_due = str(entry.get("due_date", ""))
        if (
            entry_path
            and (entry_note or entry_due)
            and entry_path not in merged
        ):
            merged[entry_path] = {
                "note": entry_note,
                "due_date": entry_due,
            }
    return merged


def _filter_hidden_items(
    items: list[dict[str, Any]],
    hidden_set: set[str],
) -> list[dict[str, Any]]:
    """Exclude exact user-hidden paths from recent lists (never Pinned)."""
    if not hidden_set:
        return items
    visible: list[dict[str, Any]] = []
    for item in items:
        raw_path = str(item.get("path", ""))
        if raw_path and normalize_local_path(raw_path) in hidden_set:
            continue
        visible.append(item)
    return visible


def snapshot_source_paths(db_override: str | None) -> list[Path]:
    """Return all external and widget files that affect the recent payload."""
    kact_db = kactivities_db_path()
    paths: list[Path] = [
        config_path(),
        history_path(),
        pinned_files_path(),
        xdg_data_home() / "recently-used.xbel",
        kact_db,
        Path(f"{kact_db}-wal"),
    ]
    if db_override:
        override_path = Path(db_override).expanduser()
        paths.append(override_path)
        paths.append(Path(f"{override_path}-wal"))
    else:
        for _source, candidate in db_locator.db_candidates(
            force_refresh=False
        ):
            if candidate.exists():
                paths.append(candidate)
                paths.append(Path(f"{candidate}-wal"))
    return paths


def collect_recent_payload(
    *,
    limit: int | None = None,
    include_missing: bool | None = None,
    db_override: str | None = None,
    force_refresh: bool = False,
) -> dict[str, Any]:
    """Aggregate recent, most-used, and pinned items with snapshot caching."""
    consume_storage_warnings()
    config = load_config()
    effective_limit = (
        limit if limit and limit > 0 else int(config["max_items"])
    )
    effective_missing = (
        bool(include_missing)
        if include_missing is not None
        else bool(config["show_missing_files"])
    )
    effective_db = db_override or (config["vscode_db_path"] or None)
    excluded_dirs = list(config["excluded_directories"])
    excluded_exts = list(config["excluded_extensions"])

    fingerprint_params = {
        "limit": effective_limit,
        "include_missing": effective_missing,
        "db_override": effective_db or "",
    }
    fingerprint: str | None = None
    if not force_refresh:
        fingerprint = compute_sources_fingerprint(
            snapshot_source_paths(effective_db),
            fingerprint_params,
        )
        cached = load_cached_snapshot(fingerprint)
        if cached is not None:
            storage_warnings = consume_storage_warnings()
            if not storage_warnings:
                return cached

    recent_files, recent_dirs = get_xbel_recent_items(
        limit=effective_limit,
        include_missing=effective_missing,
        excluded_directories=excluded_dirs,
        excluded_extensions=excluded_exts,
    )
    vscode_items, vscode_errors = fetch_vscode_items(
        limit=effective_limit,
        include_missing=effective_missing,
        db_override=effective_db,
        excluded_directories=excluded_dirs,
        excluded_extensions=excluded_exts,
        force_refresh=force_refresh,
    )

    history = load_history()
    favorites = history["favorites"]
    aliases = history.get("aliases", {})
    git_cache: dict[str, tuple[bool, str]] = {}
    pinned_raw = list_pinned_items(git_cache=git_cache)
    notes = _merge_legacy_pinned_notes(history.get("notes", {}), pinned_raw)

    vscode_items = apply_favorites(
        vscode_items,
        favorites,
        include_missing=effective_missing,
        inject_unlisted=False,
    )
    recent_files = apply_favorites(
        recent_files,
        favorites,
        expected_kind="file",
        include_missing=effective_missing,
    )
    recent_dirs = apply_favorites(
        recent_dirs,
        favorites,
        expected_kind="folder",
        include_missing=effective_missing,
    )
    most_used = build_most_used_items(
        recent_files, recent_dirs, history, limit=effective_limit
    )

    hidden_set = set(config.get("hidden_items", []))
    if hidden_set:
        vscode_items = _filter_hidden_items(vscode_items, hidden_set)
        recent_files = _filter_hidden_items(recent_files, hidden_set)
        recent_dirs = _filter_hidden_items(recent_dirs, hidden_set)
        most_used = _filter_hidden_items(most_used, hidden_set)

    all_errors = [*vscode_errors, *consume_storage_warnings()]
    payload = {
        "ok": len(vscode_errors) == 0 or len(vscode_items) > 0,
        "config": config,
        "configPath": str(config_path()),
        "vscode": apply_notes(
            apply_aliases(
                enrich_items_with_git(vscode_items, cache=git_cache), aliases
            ),
            notes,
        ),
        "recent_files": apply_notes(
            apply_aliases(add_local_file_urls(recent_files), aliases),
            notes,
        ),
        "recent_dirs": apply_notes(
            apply_aliases(
                enrich_items_with_git(
                    [{**item, "kind": "folder"} for item in recent_dirs],
                    cache=git_cache,
                ),
                aliases,
            ),
            notes,
        ),
        "most_used": apply_notes(
            apply_aliases(
                enrich_items_with_git(most_used, cache=git_cache), aliases
            ),
            notes,
        ),
        "pinned": apply_notes(
            apply_aliases(pinned_raw, aliases),
            notes,
        ),
        "favorites": favorites,
        "aliases": aliases,
        "notes": notes,
        "errors": all_errors,
    }
    if not all_errors:
        if fingerprint is None:
            fingerprint = compute_sources_fingerprint(
                snapshot_source_paths(effective_db),
                fingerprint_params,
            )
        save_cached_snapshot(fingerprint, payload)
    return payload
