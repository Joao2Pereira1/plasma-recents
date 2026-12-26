#!/usr/bin/env python3

"""Entry point for the Plasma Recents widget backend.

Aggregates recent items from VS Code and KDE/XBEL sources, exposes
persistent configuration, favorites, pinned items, Open With management,
terminal launching, and temporary drag-export operations over JSON CLI.
"""

import argparse
import json
from pathlib import Path
import sys
from typing import Any

from config_loader import (
    config_path,
    ensure_config,
    load_config,
    save_config,
)
from history import (
    apply_aliases,
    apply_favorites,
    apply_notes,
    build_most_used_items,
    history_path,
    load_history,
    set_item_alias,
    set_item_note,
    toggle_favorite,
)
from logger import log
from open_with_app import (
    add_open_with_app,
    apps_config_path,
    ensure_apps_config,
    list_apps_for_path,
    open_containing_folder,
    open_path,
)
from pinned_store import (
    add_pinned_file,
    list_pinned_items,
    pinned_files_path,
    remove_pinned_file,
    reorder_pinned_files,
    update_pinned_meta,
)
from terminal import edit_in_terminal, open_terminal
from utils.copy_path import (
    copy_file_content_result,
    copy_folder_files_result,
    copy_path_result,
)
from utils.drag_export import cleanup_drag_export, create_folder_zip
from utils.git_info import enrich_items_with_git
from utils.preview import build_item_preview
from utils.snapshot_cache import (
    compute_sources_fingerprint,
    load_cached_snapshot,
    save_cached_snapshot,
)
from utils.storage import consume_storage_warnings, xdg_data_home
import vscode_logic.database_locator as db_locator
from vscode_logic.extract_items import fetch_vscode_items, inspect_databases
from xbel_logic.extract_items import get_xbel_recent_items
from xbel_logic.kactivities import kactivities_db_path


def emit(payload: dict[str, Any]) -> None:
    """Print a JSON payload to stdout for the QML frontend."""
    sys.stdout.write(json.dumps(payload, ensure_ascii=False) + "\n")
    sys.stdout.flush()


def _emit_result(result: dict[str, Any]) -> int:
    emit(result)
    return 0 if result.get("ok") else 1


def _add_local_file_urls(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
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


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="recent-tracker",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        description=(
            "Backend for the Plasma Recents widget.\n\n"
            "Aggregates recent items from VS Code (state.vscdb) and\n"
            "KDE/XBEL (recently-used.xbel), and manages widget state.\n"
        ),
        epilog=(
            "examples:\n"
            "  python3 main.py\n"
            "  python3 main.py --list-dbs\n"
            "  python3 main.py --add-app /usr/bin/kate\n"
            "  python3 main.py --open /path/to/project --app code\n"
            "  python3 main.py --copy-path /path/to/file\n"
        ),
    )

    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="maximum number of recent items to return (default: config)",
    )
    parser.add_argument(
        "--include-missing",
        action="store_true",
        default=None,
        help="include items whose path no longer exists on disk",
    )
    parser.add_argument(
        "--list-dbs",
        action="store_true",
        help="list VS Code 'state.vscdb' databases found on disk",
    )
    parser.add_argument(
        "--inspect-dbs",
        action="store_true",
        help="inspect contents of detected VS Code databases",
    )
    parser.add_argument(
        "--db",
        metavar="PATH",
        help="path to a specific 'state.vscdb' database to use",
    )
    parser.add_argument(
        "--force-refresh",
        action="store_true",
        help="bypass VS Code database discovery cache and rescan",
    )
    parser.add_argument(
        "--list-apps",
        action="store_true",
        help="list applications configured in the 'Open With' menu",
    )
    parser.add_argument(
        "--for-path",
        metavar="PATH",
        help="filter and sort --list-apps results for the given item path",
    )
    parser.add_argument(
        "--apps-path",
        action="store_true",
        help="show the path to the 'Open With' configuration file",
    )
    parser.add_argument(
        "--add-app",
        metavar="EXECUTABLE",
        help="register a new application (.desktop or binary) in Open With",
    )
    parser.add_argument(
        "--app-name",
        metavar="NAME",
        help="display name to use with --add-app",
    )
    parser.add_argument(
        "--open",
        metavar="PATH",
        help="path to a file or folder to open with --app",
    )
    parser.add_argument(
        "--open-folder",
        metavar="PATH",
        help="open the target folder or containing folder in file manager",
    )
    parser.add_argument(
        "--open-terminal",
        metavar="PATH",
        help="open the target folder or parent directory in a terminal",
    )
    parser.add_argument(
        "--edit-in-terminal",
        metavar="PATH",
        help="open a file directly in the configured CLI editor in a terminal",
    )
    parser.add_argument(
        "--app",
        default="default",
        metavar="APP",
        help="application to use with --open (default: 'default')",
    )
    parser.add_argument(
        "--copy-path",
        metavar="PATH",
        help="copy the given path to the system clipboard",
    )
    parser.add_argument(
        "--copy-content",
        metavar="PATH",
        help="copy a UTF-8 text file's content to the system clipboard",
    )
    parser.add_argument(
        "--copy-folder-files",
        metavar="PATH",
        help="copy space-separated file names in a folder to the clipboard",
    )
    parser.add_argument(
        "--create-folder-zip",
        metavar="PATH",
        help="create a temporary ZIP archive for dragging a folder",
    )
    parser.add_argument(
        "--cleanup-drag-export",
        metavar="TOKEN",
        help="remove a temporary archive created for a folder drag",
    )
    parser.add_argument(
        "--preview",
        metavar="PATH",
        help="build a lightweight preview payload for a file or folder",
    )
    parser.add_argument(
        "--config-path",
        action="store_true",
        help="show the path to config.json",
    )
    parser.add_argument(
        "--get-config",
        action="store_true",
        help="return current validated config.json settings",
    )
    parser.add_argument(
        "--set-config",
        metavar="JSON",
        help="merge JSON object updates into config.json",
    )
    parser.add_argument(
        "--toggle-favorite",
        metavar="PATH",
        help="toggle a path in history.json favorites",
    )
    parser.add_argument(
        "--add-pinned",
        metavar="PATH",
        action="append",
        help="add an existing file or folder to the pinned list",
    )
    parser.add_argument(
        "--remove-pinned",
        metavar="PATH",
        help="remove a path from the pinned list",
    )
    parser.add_argument(
        "--reorder-pinned",
        metavar="JSON",
        help="save a JSON array with the complete pinned order",
    )
    parser.add_argument(
        "--set-alias",
        metavar="PATH",
        help="set or clear a custom display alias for a path",
    )
    parser.add_argument(
        "--alias",
        default="",
        metavar="NAME",
        help="display alias to use with --set-alias (empty clears alias)",
    )
    parser.add_argument(
        "--set-note",
        metavar="PATH",
        help="set or clear a note and/or due_date for any local item",
    )
    parser.add_argument(
        "--update-pinned-meta",
        metavar="PATH",
        help="update note and/or due_date metadata for a pinned item",
    )
    parser.add_argument(
        "--note",
        default=None,
        metavar="TEXT",
        help="short note to associate with --set-note / --update-pinned-meta",
    )
    parser.add_argument(
        "--due-date",
        default=None,
        metavar="YYYY-MM-DD",
        help="optional due date (YYYY-MM-DD) for --set-note",
    )
    return parser


def _vscode_db_is_valid(config: dict[str, Any]) -> bool:
    db_path = str(config.get("vscode_db_path", "")).strip()
    if not db_path:
        return True
    return Path(db_path).expanduser().is_file()


def _dispatch_utility_actions(args: argparse.Namespace) -> int | None:
    if args.copy_path is not None:
        return _emit_result(copy_path_result(args.copy_path))
    if args.copy_content is not None:
        return _emit_result(copy_file_content_result(args.copy_content))
    if args.copy_folder_files is not None:
        return _emit_result(copy_folder_files_result(args.copy_folder_files))
    if args.create_folder_zip is not None:
        return _emit_result(create_folder_zip(args.create_folder_zip))
    if args.cleanup_drag_export is not None:
        return _emit_result(cleanup_drag_export(args.cleanup_drag_export))
    if args.preview is not None:
        return _emit_result(build_item_preview(args.preview))
    if args.list_dbs:
        emit(
            {
                "ok": True,
                "databases": [
                    {
                        "source": src,
                        "path": str(path),
                        "exists": path.exists(),
                    }
                    for src, path in db_locator.db_candidates()
                ],
            }
        )
        return 0
    if args.inspect_dbs:
        emit(inspect_databases())
        return 0
    return None


def _dispatch_app_actions(args: argparse.Namespace) -> int | None:
    if args.apps_path:
        emit({"ok": True, "appsPath": str(ensure_apps_config())})
        return 0
    if args.list_apps:
        emit(
            {
                "ok": True,
                "appsPath": str(apps_config_path()),
                "apps": list_apps_for_path(args.for_path),
            }
        )
        return 0
    if args.add_app is not None:
        result = add_open_with_app(args.add_app, args.app_name)
        if not result.get("ok"):
            log.warning(
                f"Failed to add application '{args.add_app}': "
                f"{result.get('error')}"
            )
        return _emit_result(result)
    return None


def _dispatch_config_actions(args: argparse.Namespace) -> int | None:
    if args.config_path:
        emit({"ok": True, "configPath": str(ensure_config())})
        return 0
    if args.get_config:
        cfg = load_config()
        emit(
            {
                "ok": True,
                "configPath": str(ensure_config()),
                "config": cfg,
                "vscodeDbValid": _vscode_db_is_valid(cfg),
            }
        )
        return 0
    if args.set_config is not None:
        try:
            updates = json.loads(args.set_config)
        except json.JSONDecodeError as exc:
            return _emit_result(
                {"ok": False, "error": f"Invalid config JSON: {exc}"}
            )
        if not isinstance(updates, dict):
            return _emit_result(
                {"ok": False, "error": "Config update must be a JSON object."}
            )
        updated = save_config(updates)
        emit(
            {
                "ok": True,
                "configPath": str(config_path()),
                "config": updated,
                "vscodeDbValid": _vscode_db_is_valid(updated),
            }
        )
        return 0
    return None


def _with_pinned_metadata(result: dict[str, Any]) -> dict[str, Any]:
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


def _dispatch_pinned_actions(args: argparse.Namespace) -> int | None:
    if args.toggle_favorite is not None:
        return _emit_result(toggle_favorite(args.toggle_favorite))
    if args.add_pinned is not None:
        results = [add_pinned_file(path) for path in args.add_pinned]
        errors = [
            result.get("error") for result in results if not result.get("ok")
        ]
        history = load_history()
        aliases = history.get("aliases", {})
        notes = history.get("notes", {})
        payload: dict[str, Any] = {
            "ok": not errors,
            "added_count": sum(1 for res in results if res.get("added")),
            "errors": errors,
            "pinned": apply_notes(
                apply_aliases(list_pinned_items(), aliases), notes
            ),
        }
        if len(results) == 1:
            payload["path"] = results[0].get("path", "")
            payload["added"] = results[0].get("added", False)
            if errors:
                payload["error"] = errors[0]
        emit(payload)
        return 0 if not errors else 1
    if args.remove_pinned is not None:
        return _emit_result(
            _with_pinned_metadata(remove_pinned_file(args.remove_pinned))
        )
    if args.reorder_pinned is not None:
        try:
            paths = json.loads(args.reorder_pinned)
        except json.JSONDecodeError as exc:
            return _emit_result(
                {"ok": False, "error": f"Invalid pinned order JSON: {exc}"}
            )
        return _emit_result(
            _with_pinned_metadata(reorder_pinned_files(paths))
        )
    if args.set_alias is not None:
        return _emit_result(set_item_alias(args.set_alias, args.alias))
    if args.set_note is not None:
        note_res = set_item_note(
            args.set_note,
            note=args.note,
            due_date=args.due_date,
        )
        if note_res.get("ok"):
            # Keep legacy pinned.json metadata in sync if the item is pinned.
            update_pinned_meta(
                args.set_note,
                note=note_res.get("note", ""),
                due_date=note_res.get("due_date", ""),
            )
        return _emit_result(note_res)
    if args.update_pinned_meta is not None:
        pinned_res = update_pinned_meta(
            args.update_pinned_meta,
            note=args.note,
            due_date=args.due_date,
        )
        if pinned_res.get("ok"):
            set_item_note(
                args.update_pinned_meta,
                note=pinned_res.get("note", ""),
                due_date=pinned_res.get("due_date", ""),
            )
        return _emit_result(_with_pinned_metadata(pinned_res))
    return None


def _dispatch_open_actions(args: argparse.Namespace) -> int | None:
    if args.open is not None:
        log.info(f"Opening target path '{args.open}' using app '{args.app}'")
        return _emit_result(open_path(args.open, args.app))
    if args.open_folder is not None:
        return _emit_result(open_containing_folder(args.open_folder))
    if args.open_terminal is not None:
        configured_terminal = load_config().get("terminal") or None
        return _emit_result(
            open_terminal(
                args.open_terminal,
                configured_terminal=configured_terminal,
            )
        )
    if args.edit_in_terminal is not None:
        cfg = load_config()
        return _emit_result(
            edit_in_terminal(
                args.edit_in_terminal,
                configured_editor=cfg.get("terminal_editor") or None,
                configured_terminal=cfg.get("terminal") or None,
            )
        )
    return None


def _snapshot_source_paths(db_override: str | None) -> list[Path]:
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


def _collect_recent_payload(args: argparse.Namespace) -> dict[str, Any]:
    consume_storage_warnings()
    config = load_config()
    limit = (
        args.limit
        if args.limit and args.limit > 0
        else int(config["max_items"])
    )
    include_missing = (
        bool(args.include_missing)
        if args.include_missing is not None
        else bool(config["show_missing_files"])
    )
    db_override = args.db or (config["vscode_db_path"] or None)
    excluded_dirs = list(config["excluded_directories"])
    excluded_exts = list(config["excluded_extensions"])

    fingerprint = compute_sources_fingerprint(
        _snapshot_source_paths(db_override),
        {
            "limit": limit,
            "include_missing": include_missing,
            "db_override": db_override or "",
        },
    )
    if not args.force_refresh:
        cached = load_cached_snapshot(fingerprint)
        if cached is not None:
            storage_warnings = consume_storage_warnings()
            if not storage_warnings:
                return cached

    recent_files, recent_dirs = get_xbel_recent_items(
        limit=limit,
        include_missing=include_missing,
        excluded_directories=excluded_dirs,
        excluded_extensions=excluded_exts,
    )
    vscode_items, vscode_errors = fetch_vscode_items(
        limit=limit,
        include_missing=include_missing,
        db_override=db_override,
        excluded_directories=excluded_dirs,
        excluded_extensions=excluded_exts,
        force_refresh=bool(args.force_refresh),
    )

    history = load_history()
    favorites = history["favorites"]
    aliases = history.get("aliases", {})
    notes: dict[str, dict[str, str]] = dict(history.get("notes", {}))
    git_cache: dict[str, tuple[bool, str]] = {}
    pinned_raw = list_pinned_items(git_cache=git_cache)
    # Surface legacy pinned.json notes/deadlines across all tabs too.
    for entry in pinned_raw:
        entry_path = str(entry.get("path", ""))
        entry_note = str(entry.get("note", ""))
        entry_due = str(entry.get("due_date", ""))
        if (
            entry_path
            and (entry_note or entry_due)
            and entry_path not in notes
        ):
            notes[entry_path] = {
                "note": entry_note,
                "due_date": entry_due,
            }

    vscode_items = apply_favorites(
        vscode_items,
        favorites,
        include_missing=include_missing,
        inject_unlisted=False,
    )
    recent_files = apply_favorites(
        recent_files,
        favorites,
        expected_kind="file",
        include_missing=include_missing,
    )
    recent_dirs = apply_favorites(
        recent_dirs,
        favorites,
        expected_kind="folder",
        include_missing=include_missing,
    )
    most_used = build_most_used_items(
        recent_files, recent_dirs, history, limit=limit
    )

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
            apply_aliases(_add_local_file_urls(recent_files), aliases),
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
        save_cached_snapshot(fingerprint, payload)
    return payload


def main(argv: list[str] | None = None) -> int:
    """Run the backend CLI and emit JSON results to stdout."""
    if argv is None:
        argv = sys.argv[1:]

    args = _build_parser().parse_args(argv)

    try:
        log.debug("Executing CLI command with arguments: %s", argv)
        for dispatcher in (
            _dispatch_utility_actions,
            _dispatch_app_actions,
            _dispatch_config_actions,
            _dispatch_pinned_actions,
            _dispatch_open_actions,
        ):
            code = dispatcher(args)
            if code is not None:
                return code

        emit(_collect_recent_payload(args))
        return 0
    except Exception as exc:
        log.error(f"Unhandled critical exception: {exc}", exc_info=True)
        emit(
            {
                "ok": False,
                "error": str(exc),
                "appsPath": "",
                "items": [],
            }
        )
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
