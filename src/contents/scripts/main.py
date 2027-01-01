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
    hide_item,
    load_config,
    save_config,
    unhide_item,
)
from history import (
    set_item_alias,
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
    remove_pinned_file,
    reorder_pinned_files,
)
from recents_service import (
    attach_pinned_metadata,
    collect_recent_payload,
    save_pinned_note,
    save_universal_note,
)
from terminal import edit_in_terminal, open_terminal
from utils.copy_path import (
    copy_file_content_result,
    copy_folder_files_result,
    copy_path_result,
)
from utils.drag_export import cleanup_drag_export, create_folder_zip
from utils.preview import build_item_preview
import vscode_logic.database_locator as db_locator
from vscode_logic.extract_items import inspect_databases


def emit(payload: dict[str, Any]) -> None:
    """Print a JSON payload to stdout for the QML frontend."""
    sys.stdout.write(json.dumps(payload, ensure_ascii=False) + "\n")
    sys.stdout.flush()


def _emit_result(result: dict[str, Any]) -> int:
    emit(result)
    return 0 if result.get("ok") else 1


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
        "--hide-item",
        metavar="PATH",
        help="hide an exact path from recent lists without touching Pinned",
    )
    parser.add_argument(
        "--unhide-item",
        metavar="PATH",
        help="restore a previously hidden path in recent lists",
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
    if args.hide_item is not None:
        return _emit_result(hide_item(args.hide_item))
    if args.unhide_item is not None:
        return _emit_result(unhide_item(args.unhide_item))
    return None


def _dispatch_pinned_actions(args: argparse.Namespace) -> int | None:
    if args.toggle_favorite is not None:
        return _emit_result(toggle_favorite(args.toggle_favorite))
    if args.add_pinned is not None:
        results = [add_pinned_file(path) for path in args.add_pinned]
        errors = [
            result.get("error") for result in results if not result.get("ok")
        ]
        payload: dict[str, Any] = attach_pinned_metadata(
            {
                "ok": not errors,
                "added_count": sum(1 for res in results if res.get("added")),
                "errors": errors,
                "pinned": list_pinned_items(),
            }
        )
        if len(results) == 1:
            payload["path"] = results[0].get("path", "")
            payload["added"] = results[0].get("added", False)
            if errors:
                payload["error"] = errors[0]
        emit(payload)
        return 0 if not errors else 1
    if args.remove_pinned is not None:
        return _emit_result(
            attach_pinned_metadata(remove_pinned_file(args.remove_pinned))
        )
    if args.reorder_pinned is not None:
        try:
            paths = json.loads(args.reorder_pinned)
        except json.JSONDecodeError as exc:
            return _emit_result(
                {"ok": False, "error": f"Invalid pinned order JSON: {exc}"}
            )
        return _emit_result(
            attach_pinned_metadata(reorder_pinned_files(paths))
        )
    if args.set_alias is not None:
        return _emit_result(set_item_alias(args.set_alias, args.alias))
    if args.set_note is not None:
        return _emit_result(
            save_universal_note(
                args.set_note,
                note=args.note,
                due_date=args.due_date,
            )
        )
    if args.update_pinned_meta is not None:
        return _emit_result(
            save_pinned_note(
                args.update_pinned_meta,
                note=args.note,
                due_date=args.due_date,
            )
        )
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

        emit(
            collect_recent_payload(
                limit=args.limit,
                include_missing=args.include_missing,
                db_override=args.db,
                force_refresh=bool(args.force_refresh),
            )
        )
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
