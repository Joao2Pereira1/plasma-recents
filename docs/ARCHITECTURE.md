# Architecture — Plasma Recents

Última atualização: 2027-01-01 (v1.7.0-dev)

## Overview

**Plasma Recents** (`Pereira.RecentsTracker`) is a KDE Plasma 6 widget split strictly into two layers:

- **QML UI (`src/contents/ui/`)** — presentation, structured + fuzzy filtering, optimistic in-memory updates, keyboard navigation, menus/dialogs, quick preview, drag-and-drop, and settings UI.
- **Python 3 Backend (`src/contents/scripts/`)** — stdlib-only CLI responsible for reading external history databases (read-only), validating paths, atomic JSON persistence, Git HEAD reading, preview generation, and spawning external applications/terminals.

```text
KDE Plasma 6
   │
   ├── src/contents/config/config.qml     (Plasma 6 settings categories: General, Exclusions, Shortcuts)
   ├── src/contents/ui/main.qml           (visual orchestrator, tabs, preview, layout)
   ├── src/contents/ui/configGeneral.qml  (Plasma 6 General settings page)
   ├── src/contents/ui/configExclusions.qml (Exclusions & hidden items management)
   ├── src/contents/ui/configShortcuts.qml  (Customizable shortcuts with conflict detection)
   ├── src/contents/ui/js/
   │    ├── itemUtils.js                  (file categories, KDE MIME icons, project colors)
   │    ├── dateUtils.js                  (relative times, due-date badges, flexible parser)
   │    ├── searchUtils.js                (structured filters + fuzzy matcher)
   │    ├── itemStateUtils.js             (normalization + pure optimistic state helpers)
   │    └── shortcutUtils.js              (shortcut defaults, normalization, conflict checks)
   └── src/contents/ui/components/
        ├── BackendClient.qml             (DataSource JSON-over-CLI bridge + shQuote)
        ├── ItemActionsController.qml     (backend-mutating actions & optimistic rollback)
        ├── SearchFilterBar.qml           (search field, Type/Time filter menus, match count)
        ├── CrossTabMatchesBar.qml        (clickable match counts in other tabs during search)
        ├── ShortcutController.qml        (centralized configurable popup keyboard shortcuts)
        ├── ShortcutCaptureButton.qml     (click-to-record shortcut button for settings)
        ├── RecentItemDelegate.qml        (item card, clickable note/deadline strip, actions)
        ├── ItemDragHandle.qml            (file drag & temporary folder ZIP state machine)
        ├── ItemMenus.qml                 (Open With, context menu, Add Pinned menu)
        ├── ItemDialogs.qml               (Rename Alias, Note/Deadline & file/folder pickers)
        ├── PreviewOverlay.qml            (quick preview overlay: text, MD, image, folder, PDF)
        ├── PinnedDropArea.qml            (drop import & pinned reordering)
        └── PlasmoidIcon.qml              (panel icon)
             │
             │  python3 main.py <args>  (JSON on stdout)
             ▼
   src/contents/scripts/main.py           (CLI parser & domain dispatchers)
        ├── recents_service.py            (payload aggregation, snapshot cache, note sync)
        ├── utils/storage.py              (XDG paths, safe_sqlite_copy, atomic JSON, corrupt archiving)
        ├── utils/snapshot_cache.py       (mtime/size/inode disk snapshot cache, 5-min TTL)
        ├── utils/blacklist.py            (cached BlacklistFilter for dirs & extensions)
        ├── utils/copy_path.py            (Wayland/X11 clipboard: path, content, folder files)
        ├── utils/drag_export.py          (ZIP_STORED private temp folder ZIPs, 80 MB / 2000 limit)
        ├── utils/git_info.py             (reads .git/HEAD & worktrees with shared refresh cache)
        ├── utils/preview.py              (on-demand preview builder; optional pdftoppm for PDF)
        ├── app_catalog.py                (unified app names, default args & MIME groups)
        ├── config_loader.py              (config.json validation & defaults)
        ├── history.py                    (history.json: favorites, usage, frecency, aliases, notes)
        ├── pinned_store.py               (pinned.json: curated ordered files & folders)
        ├── open_with_app.py              (apps.json CRUD, .desktop parsing, MIME & launching)
        ├── terminal.py                   (terminal detection & CLI editors / Edit in Terminal)
        ├── logger.py                     (RotatingFileHandler 2 MB × 4, RECENTS_TRACKER_LOG_LEVEL)
        ├── vscode_logic/                 (cached registry, cached DB locator, SQLite reader)
        └── xbel_logic/                   (KDE recently-used.xbel + kactivitymanagerd merger)
```

## Persistent Data Layout (XDG)

External sources (`state.vscdb`, `recently-used.xbel`, `kactivitymanagerd/resources/database`) are strictly **read-only**. SQLite databases are always copied to a temporary directory (including `-wal` and `-shm` sidecars) via `safe_sqlite_copy()` before querying.

All widget-owned JSON files are written atomically via `utils/storage.py:write_json_atomic()` (temp file in same directory → `flush()` → `os.fsync()` → `os.replace()`). Invalid JSON files are logged and never deleted.

| Path | Responsibility |
|---|---|
| `$XDG_CONFIG_HOME/recents-tracker-widget/config.json` | User settings (`max_items`, `page_size`, tab visibility, `colored_badges`, `excluded_directories`, `excluded_extensions`, `hidden_items`, `terminal_editor`, `shortcuts`, `preview_shortcut`, overrides) |
| `$XDG_CONFIG_HOME/recents-tracker-widget/apps.json` | Applications for **Open With** (`mime_types`, `supports_directories`, `terminal`) |
| `$XDG_CONFIG_HOME/recents-tracker-widget/history.json` | Favorites, per-extension application usage, frecency timestamps, local `aliases`, and universal item `notes` (`note` + `due_date`) |
| `$XDG_CONFIG_HOME/recents-tracker-widget/pinned.json` | Curated independent Pinned list (ordered files and folders, with legacy metadata sync) |
| `$XDG_CACHE_HOME/recents-tracker-widget/vscode_installs_cache.json` | Cached VS Code `state.vscdb` discovery results (1-hour TTL) |
| `$XDG_CACHE_HOME/recents-tracker-widget/snapshot.json` | Disk snapshot cache indexed by source file `mtime`, size, and inode (5-minute TTL) |
| `$XDG_CACHE_HOME/recents-tracker-widget/drag-exports/` | Private (`0700`) temporary folder ZIP archives (24-hour retention) |
| `$XDG_STATE_HOME/recent-tracker/widget.log` | Rotating diagnostic log (max 2 MB per file, 3 backups, ~8 MB total cap) |

See [payload_example.json](./payload_example.json) for a sample default JSON payload returned by `python3 src/contents/scripts/main.py`.

## Optimistic UI State Model

Local item mutations (`--toggle-favorite`, `--add-pinned`/`--remove-pinned`, `--reorder-pinned`, `--set-alias`, `--set-note`) are coordinated by `ItemActionsController.qml`, updating QML arrays immediately via pure immutable helpers in `itemStateUtils.js` (`applyFavoriteToItems`, `applyAliasToItems`, `applyNoteToItems`, `reorderItemsByPaths`, `applyPinnedToggleToItems`) and calling `applyFilter()`. Backend errors automatically roll back the affected item without triggering a full `refresh(false)`.

## Extending the Project

- **Add a known Open With app**: add one entry to `APP_CATALOG` in `src/contents/scripts/app_catalog.py`.
- **Add a VS Code / IDE variant**: add one entry to `VSCODE_REGISTRY` in `src/contents/scripts/vscode_logic/vscode_registry.py`.
- **Add a CLI action**: implement logic in its domain module, wire it in a dispatcher in `src/contents/scripts/main.py`, and call it through `BackendClient.callJson()` from QML.
- **Verify changes**: see [COMMANDS.md](./COMMANDS.md) (`bash .githooks/pre-push`).
