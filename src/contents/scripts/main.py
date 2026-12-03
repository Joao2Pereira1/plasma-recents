#!/usr/bin/env python3

"""Entry point for the recent-items widget backend.

Aggregates recent items from two independent sources:
- VS Code recent files, folders and workspaces, via
  vscode_logic.extract_items.
- KDE/XBEL recent files and directories, via
  xbel_logic.extract_items.

The CLI also exposes operations for database inspection, application
management, opening paths, and clipboard utilities.
"""

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from config_loader import (
    config_path,
    ensure_config,
    load_config,
    save_config,
)
from history import (
    add_pinned_file,
    apply_favorites,
    build_most_used_items,
    list_pinned_items,
    load_history,
    remove_pinned_file,
    reorder_pinned_files,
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
from terminal import open_terminal
from utils.copy_path import copy_path_result
from utils.drag_export import cleanup_drag_export, create_folder_zip
import vscode_logic.database_locator as db_locator
from vscode_logic.extract_items import fetch_vscode_items
from xbel_logic.extract_items import get_xbel_recent_items


def emit(payload: dict[str, Any]) -> None:
    """Print a JSON payload to stdout for the QML frontend."""
    sys.stdout.write(json.dumps(payload, ensure_ascii=False) + "\n")
    sys.stdout.flush()


def _add_local_file_urls(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Return file items with percent-encoded local URLs for drag-and-drop."""
    result: list[dict[str, Any]] = []
    for item in items:
        item_copy = dict(item)
        path = str(item_copy.get("path", ""))
        kind = str(item_copy.get("kind", "file"))
        if path and kind == "file":
            try:
                item_copy["url"] = Path(path).expanduser().resolve(
                    strict=False
                ).as_uri()
            except (OSError, RuntimeError, ValueError):
                item_copy["url"] = ""
        result.append(item_copy)
    return result


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="recent-tracker",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        description=(
            "Backend for the Recents Tracker widget.\n\n"
            "Aggregates recent items from two independent sources:\n"
            "  - VS Code (recent files, folders and workspaces), read\n"
            "    directly from the 'state.vscdb' SQLite database.\n"
            "  - KDE/XBEL (recent files and directories from the system),\n"
            "    read from KDE's XBEL file.\n"
        ),
        epilog=(
            "examples:\n"
            "  # Output JSON with recent items\n"
            "  python3 main.py\n\n"
            "  # List VS Code databases found on the system\n"
            "  python3 main.py --list-dbs\n\n"
            "  # Add a new application to the 'Open With' menu\n"
            "  python3 main.py --add-app /usr/bin/kate\n\n"
            "  # Open a folder with the configured 'code' application\n"
            "  python3 main.py --open /path/to/project --app code\n\n"
            "  # Copy a path to the clipboard\n"
            "  python3 main.py --copy-path /path/to/file\n"
        ),
    )

    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="maximum number of recent items to return (default: 40)",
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
        help="pin or unpin a path in history.json favorites",
    )
    parser.add_argument(
        "--add-pinned",
        metavar="PATH",
        action="append",
        help="add an existing file to the independent pinned-files list",
    )
    parser.add_argument(
        "--remove-pinned",
        metavar="PATH",
        help="remove a file from the pinned-files list",
    )
    parser.add_argument(
        "--reorder-pinned",
        metavar="JSON",
        help="save a JSON array with the complete pinned-file order",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    """Run the backend CLI and emit JSON results to stdout."""
    if argv is None:
        argv = sys.argv[1:]

    args = _build_parser().parse_args(argv)

    try:
        log.info(f"Executing CLI command with arguments: {argv}")

        if args.copy_path is not None:
            result = copy_path_result(args.copy_path)
            emit(result)
            return 0 if result.get("ok") else 1

        if args.create_folder_zip is not None:
            result = create_folder_zip(args.create_folder_zip)
            emit(result)
            return 0 if result.get("ok") else 1

        if args.cleanup_drag_export is not None:
            result = cleanup_drag_export(args.cleanup_drag_export)
            emit(result)
            return 0 if result.get("ok") else 1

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
            emit(db_locator.inspect_databases())
            return 0

        if args.apps_path:
            emit({"ok": True, "appsPath": str(ensure_apps_config())})
            return 0

        if args.list_apps:
            apps = list_apps_for_path(args.for_path)
            emit(
                {
                    "ok": True,
                    "appsPath": str(apps_config_path()),
                    "apps": apps,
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
            emit(result)
            return 0 if result.get("ok") else 1

        if args.config_path:
            emit({"ok": True, "configPath": str(ensure_config())})
            return 0

        if args.get_config:
            emit(
                {
                    "ok": True,
                    "configPath": str(ensure_config()),
                    "config": load_config(),
                }
            )
            return 0

        if args.set_config is not None:
            try:
                updates = json.loads(args.set_config)
            except json.JSONDecodeError as exc:
                emit({"ok": False, "error": f"Invalid config JSON: {exc}"})
                return 1
            if not isinstance(updates, dict):
                emit(
                    {
                        "ok": False,
                        "error": "Config update must be a JSON object.",
                    }
                )
                return 1
            updated = save_config(updates)
            emit(
                {
                    "ok": True,
                    "configPath": str(config_path()),
                    "config": updated,
                }
            )
            return 0

        if args.toggle_favorite is not None:
            result = toggle_favorite(args.toggle_favorite)
            emit(result)
            return 0 if result.get("ok") else 1

        if args.add_pinned is not None:
            results = [add_pinned_file(path) for path in args.add_pinned]
            errors = [
                result.get("error")
                for result in results
                if not result.get("ok")
            ]
            payload = {
                "ok": not errors,
                "added_count": sum(
                    1 for result in results if result.get("added")
                ),
                "errors": errors,
                "pinned": list_pinned_items(),
            }
            if len(results) == 1:
                payload["path"] = results[0].get("path", "")
                payload["added"] = results[0].get("added", False)
                if errors:
                    payload["error"] = errors[0]
            emit(payload)
            return 0 if not errors else 1

        if args.remove_pinned is not None:
            result = remove_pinned_file(args.remove_pinned)
            emit(result)
            return 0 if result.get("ok") else 1

        if args.reorder_pinned is not None:
            try:
                paths = json.loads(args.reorder_pinned)
            except json.JSONDecodeError as exc:
                emit(
                    {
                        "ok": False,
                        "error": f"Invalid pinned order JSON: {exc}",
                    }
                )
                return 1
            result = reorder_pinned_files(paths)
            emit(result)
            return 0 if result.get("ok") else 1

        if args.open is not None:
            log.info(
                f"Opening target path '{args.open}' using app '{args.app}'"
            )
            result = open_path(args.open, args.app)
            emit(result)
            return 0 if result.get("ok") else 1

        if args.open_folder is not None:
            result = open_containing_folder(args.open_folder)
            emit(result)
            return 0 if result.get("ok") else 1

        if args.open_terminal is not None:
            configured_terminal = load_config().get("terminal") or None
            result = open_terminal(
                args.open_terminal,
                configured_terminal=configured_terminal,
            )
            emit(result)
            return 0 if result.get("ok") else 1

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

        recent_files, recent_dirs = get_xbel_recent_items(
            limit=limit,
            include_missing=include_missing,
            excluded_directories=excluded_dirs,
        )
        vscode_items, vscode_errors = fetch_vscode_items(
            limit=limit,
            include_missing=include_missing,
            db_override=db_override,
            excluded_directories=excluded_dirs,
            force_refresh=bool(args.force_refresh),
        )

        history = load_history()
        favorites = history["favorites"]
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

        emit(
            {
                "ok": len(vscode_errors) == 0 or len(vscode_items) > 0,
                "config": config,
                "configPath": str(config_path()),
                "vscode": vscode_items,
                "recent_files": _add_local_file_urls(recent_files),
                "recent_dirs": recent_dirs,
                "most_used": most_used,
                "pinned": list_pinned_items(),
                "favorites": favorites,
                "errors": vscode_errors,
            }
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
