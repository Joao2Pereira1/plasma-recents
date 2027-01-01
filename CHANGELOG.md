# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/).

## [Unreleased]

## [1.7.0] - 2027-01-01

### Added

* **Modular Plasma 6 Settings (`RF-114`)**: Split `src/contents/config/config.qml` into three dedicated categories — **General** (`configGeneral.qml`), **Exclusions** (`configExclusions.qml`), and **Shortcuts** (`configShortcuts.qml`) — with partial per-page saving via `--set-config` and responsive `ScrollView` / `Kirigami.FormLayout` layouts.
* **Customizable Keyboard Shortcuts & Conflict Detection (`RF-113`, `RF-64`)**: Persisted a 10-action `shortcuts` map in `config.json` (backwards-compatible with `preview_shortcut`), added click-to-record `ShortcutCaptureButton.qml`, pure `js/shortcutUtils.js` conflict detection and reset controls, plus `Ctrl+D` (toggle favorite), `Delete` (unpin selected item on Pinned), and `Ctrl+Tab` / `Ctrl+Shift+Tab` (cycle visible tabs) with automatic search-input typing protection.
* **Hide Individual Recent Items (`RF-62`)**: Added **Hide from Recents** in the context menu (`ItemMenus.qml`) with optimistic in-memory removal and rollback (`ItemActionsController.qml`, `itemStateUtils.js`), `--hide-item` / `--unhide-item` CLI flags, backend filtering in `recents_service.py` (leaving `Pinned` and Favorites in `history.json` intact), and per-item **Restore** / **Restore All** management in the **Exclusions** settings page.
* Added automated unit and CLI tests covering `shortcuts` validation/sync, `hidden_items` persistence and filtering, and `--hide-item` / `--unhide-item` (`tests/test_config_loader.py`, `tests/test_recents_service.py`, `tests/test_main_cli.py`, 120/120 `pytest` passing).

## [1.6.1] - 2026-12-30

### Security

* **No-Network Markdown Previews (`utils/preview.py`)**: Sanitize remote Markdown (`![alt](https?://...)`) and HTML (`<img ...>`) image references in memory before sending preview content to QML, without ever modifying original files on disk.
* **Safer `--app` Fallback (`open_with_app.py`)**: Restrict unregistered free-command fallback in `resolve_app_command()` to a single valid executable without extra arguments and reject shell interpreters (`sh`, `bash`, `zsh`, `dash`, `ksh`, `fish`); custom multi-argument commands continue to work when registered in `apps.json` or `VSCODE_REGISTRY`.
* **Private State Permissions (`utils/storage.py`)**: Create widget config and cache directories with `0700` permissions and apply `0600` permissions before atomic replacement in `write_json_atomic()`.
* **Defensive I/O & Config Limits (`utils/copy_path.py`, `xbel_logic/extract_items.py`, `config_loader.py`)**: Enforce bounded `max_bytes + 1` reads and a 5-second clipboard timeout in `copy_path.py`, cap `recently-used.xbel` parsing at 20 MB, clamp `max_items` (≤ 500) and `page_size` (≤ 200), and update supported versions in `SECURITY.md` to `1.6.x`.

### Fixed

* **Force-Refresh Snapshot Fingerprint (`recents_service.py`)**: Defer snapshot fingerprint computation until after `fetch_vscode_items(..., force_refresh=True)` completes so newly discovered databases are included in the saved snapshot fingerprint.
* **Note Sync Error Logging (`recents_service.py`)**: Log warnings when secondary note synchronization between `history.json` and `pinned.json` fails due to a write error.

### Improved

* **Domain & UI Modularity (`recents_service.py`, `ItemActionsController.qml`)**: Extracted payload aggregation, snapshot caching, and note synchronization from `main.py` into `recents_service.py`; extracted backend-mutating actions and optimistic state rollback from `main.qml` into `ItemActionsController.qml` (reducing `main.qml` from 1,826 to 1,149 lines).
* **Test Coverage & Documentation**: Added 13 new unit and adversarial security tests across `tests/test_recents_service.py`, `tests/test_security.py`, `tests/test_open_with_app.py`, `tests/test_copy_path.py`, and `tests/test_config_loader.py` (116/116 `pytest` passing), and updated `docs/ARCHITECTURE.md`.

## [1.6.0] - 2026-12-26

### Added

* **Cross-Tab Search Matches (`CrossTabMatchesBar.qml`, `searchUtils.js`)**: When searching or filtering, automatically displays clickable match counts for other visible tabs (e.g. `VS Code (2)`, `Pinned (1)`), emphasized when the active tab has 0 matches.
* **Disk Snapshot Cache (`utils/snapshot_cache.py`)**: Caches the full backend payload in `$XDG_CACHE_HOME/recents-tracker-widget/snapshot.json` indexed by source file `mtime`, size, and inode (`recently-used.xbel`, `kactivitymanagerd`, `state.vscdb`, and widget JSONs; 5-minute TTL, bypassed on `--force-refresh`).
* **Smart Popup Reopen Debounce (`main.qml`)**: Reuses in-memory data when the popup is reopened within 5 seconds of closing, avoiding redundant backend refreshes.
* **Corrupted JSON Archiving & Warnings (`utils/storage.py`)**: Preserves invalid JSON files on read, automatically archives them to `<name>.corrupt.<YYYYMMDD-HHMMSS>.json` before any overwrite, and surfaces clear warnings in `alertBanner`.
* **Shortcut Tooltips**: Added keyboard shortcut hints (`Open (Enter)`, `Copy path (Ctrl+Shift+C)`) to item row action tooltips.
* Unit tests for `BlacklistFilter`, shared `git_cache`, `validate_due_date`, `app_catalog`, corrupted JSON archiving, and snapshot cache invalidation (`tests/test_snapshot_cache.py`, `tests/test_storage.py`, `tests/test_blacklist.py`, `tests/test_git_info.py`).

### Improved

* **Backend Performance & Modularity**: Extracted unified `app_catalog.py` (single source of truth for app names and MIME groups), added LRU-cached `BlacklistFilter` (skipping redundant `isdir` checks on known files), shared a single `git_cache` across all 4 lists per refresh, eliminated duplicate `apps.json` reads in `open_path()`, cached `get_vscode_commands()`, and unified `validate_due_date()` in `utils/storage.py`.
* **Frontend QML/JS Modularity**: Split `itemUtils.js` into 4 focused `.pragma library` modules (`itemUtils.js`, `dateUtils.js`, `searchUtils.js`, `itemStateUtils.js`); extracted `ItemDragHandle.qml`, `ItemDialogs.qml`, `SearchFilterBar.qml`, and `ShortcutController.qml`; removed duplicate `Keys.onPressed` handlers in `main.qml`.
* **Documentation & Agent Context**: Added `AGENTS.md`, `docs/COMMANDS.md`, and `docs/STATUS.md`; updated `README.md`, `docs/ARCHITECTURE.md`, `docs/payload_example.json`, and `CONTRIBUTING.md` (Conventional Commits) to match `v1.5.0`–`v1.6.0`.

## [1.5.0] - 2026-12-23

### Added

* **Universal Notes & Deadlines (`history.py`, `--set-note`)**: Attach a short note and optional due date to any item across all tabs (**VS Code**, **Files**, **Folders**, **Most Used**, and **Pinned**), persisted in `history.json` and automatically synced across tabs (with backwards-compatible migration/sync for legacy `pinned.json` notes).
* **Clickable Note & Deadline Strip (`RecentItemDelegate.qml`)**: Dedicated strip directly on item cards (0 px when empty) showing up to 2 wrapped lines with full-text tooltip, readable date + countdown (`20 Dec - Today`, `20 Dec - 3d`, `20 Dec - Overdue 2d`), automatic urgency color progression (neutral `>3d` → amber `≤3d / Today` → red `Overdue`), click-to-edit, and a hover `×` button to clear in one click.
* **Flexible Date Input Dialog & `Ctrl+E` Shortcut (`ItemMenus.qml`, `main.qml`)**: Edit notes/deadlines from the context menu in any tab, by clicking the note strip, or with `Ctrl+E`. Accepts `YYYY-MM-DD`, `DD/MM`, or day-only (`20` → next upcoming occurrence) alongside quick buttons (`Today`, `Tomorrow`, `+3d`, `+7d`, `Clear`) and live date preview/validation.
* **Note & Deadline Search Filters (`itemUtils.js`)**: Added `has:note` / `tem:nota` and `has:due` / `tem:prazo` structured search tokens in addition to fuzzy note search.
* Unit and CLI tests for universal item notes, date validation, and clearing (`tests/test_history.py`, `tests/test_main_cli.py`).

### Improved

* Saving or clearing notes and deadlines updates all 5 tabs optimistically in memory without triggering a full backend refresh, with automatic rollback on error.
* Removed the duplicate Row 1 deadline badge now that deadlines appear directly inside the note strip.

## [1.4.1] - 2026-12-22

### Fixed

* **Bounded Log Rotation (`logger.py`)**: Configured `RotatingFileHandler` with `maxBytes=2 MB` and `backupCount=3` (~8 MB total cap), fixing unbounded log growth caused by `backupCount=0` never rotating in Python's stdlib. Also added `delay=True`, `propagate=False`, and an optional `RECENTS_TRACKER_LOG_LEVEL` environment variable override (default `INFO`).
* **Eliminated Per-Refresh Log Spam**: Demoted repetitive unavailable XBEL path warnings (`xbel_logic/extract_items.py`), blacklisted VS Code path entries (`vscode_logic/extract_items.py`), routine CLI invocations (`main.py`), and explicit DB overrides (`database_locator.py`) to `DEBUG` with lazy `%s` formatting, preventing log and `plasmashell` stderr flooding.
* Preserved custom display aliases in Pinned CLI responses (`--add-pinned`, `--remove-pinned`, `--reorder-pinned`, `--update-pinned-meta`).

### Improved

* **Optimistic In-Memory UI Updates (`main.qml`, `itemUtils.js`)**: Favoriting, pinning/unpinning, renaming aliases, editing Pinned notes/deadlines, and reordering Pinned items now update immediately in memory without triggering a full backend refresh, with automatic rollback on error and versioned sync for rapid clicks.
* **Neutral Badges by Default (`colored_badges`)**: Switched category, project, and Git branch badges to subtle theme-neutral tones by default while keeping critical semantic alerts (`NOT FOUND`, overdue/soon deadlines). Colorful badges remain opt-in via `colored_badges` in `config.json` and Plasma Settings.
* Added automated tests for log rotation bounds, XBEL unavailable-path logging, `colored_badges` validation, and Pinned alias preservation (`tests/test_logger.py`, `tests/test_xbel_extract.py`, `tests/test_config_loader.py`, `tests/test_main_cli.py`).

## [1.4.0] - 2026-12-20

### Added

* **Quick Preview (`PreviewOverlay.qml`, `--preview`)**: Press `Space` (configurable via `preview_shortcut` in `config.json` / Settings) on a selected item with list focus, or use **Preview** in the context menu, to inspect text/code (up to 32 KB), rendered Markdown (`Text.MarkdownText`), images, folder contents, and optional PDF first-page previews via `pdftoppm`.
* Unit and CLI tests for item preview and `preview_shortcut` (`tests/test_preview.py`).

## [1.3.0] - 2026-12-20

### Added

* **Structured Search Syntax**: Support `ext:`, `tipo:`/`type:`, `modificado:`/`modified:`, `projeto:`/`project:`, and `-exclude` (extensible PT/EN synonyms) combined with fuzzy search in `itemUtils.js`.
* **Compact Search Filter Buttons**: Added Type (`view-filter`) and Time (`view-history`) filter buttons inline with the search bar without adding vertical height.
* **Item Aliases (`--set-alias`)**: Rename any item locally via **Rename (Alias)…** in the context menu while keeping the real path intact and searchable.
* **Pinned Notes & Deadlines (`--update-pinned-meta`)**: Attach optional short notes and `YYYY-MM-DD` due dates to Pinned items via **Edit Note / Deadline…**, displaying urgency countdown badges on Row 1 and subtle conditional note lines (0 px when empty).
* Automated tests for aliases and Pinned note/due-date persistence (`tests/test_history.py`, `tests/test_pinned_store.py`, `tests/test_main_cli.py`).

## [1.2.0] - 2026-12-20

### Added

* **File Category Badges & Native KDE/Breeze Icons**: Display `PDF`, `IMAGE`, `CODE`, `DOC`, `VIDEO`, `AUDIO`, `ARCHIVE`, and `FILE` badges alongside native KDE/Breeze MIME icons (`Kirigami.Icon`).
* **Deterministic Project Accent Colors**: Stable path-hash colors for folders and workspaces to distinguish similarly named projects (e.g. multiple `codebase` folders).
* **Git Repository & Branch Detection (`utils/git_info.py`)**: Detect `.git` repositories (including worktrees/submodules) by reading `.git/HEAD` directly without spawning `git`, showing `folder-git` icons and a compact branch badge.
* **Edit in Terminal (`--edit-in-terminal`)**: Direct context-menu action to open files in a CLI editor inside the terminal, with configurable `terminal_editor` (command name or binary path) and automatic fallback (`$VISUAL`/`$EDITOR` → `micro` → `nvim` → `vim` → `nano`).
* **Copy Keyboard Shortcuts**: `Ctrl+Shift+C` copies the selected item's path and `Ctrl+Alt+C` copies file content or folder file list.
* Automated tests for Git detection and `Edit in Terminal` (`tests/test_git_info.py`, `tests/test_terminal.py`).

### Improved

* Clarified Pinned reorder handle label to `Reorder` / `Reorder / Drag` with descriptive tooltips.
* Improved footer readability (`Updated ... - N` with slightly larger font and higher contrast).

## [1.1.0] - 2026-12-20

### Added

* **KDE `kactivitymanagerd` Integration (`xbel_logic/kactivities.py`)**: Merge read-only temporary copies of KDE's activity SQLite database with XBEL recents to capture PDFs and files not written to `recently-used.xbel`.
* **Excluded File Extensions (`excluded_extensions`)**: Filter unwanted file types (e.g. `.png`, `.tmp`) across recent tabs while keeping Pinned untouched, configurable in `config.json` and Plasma Settings.
* Automated tests for `kactivitymanagerd`, symlink deduplication, MIME defaults, and `excluded_extensions` (`tests/test_kactivities.py`).

### Fixed

* Sort XBEL bookmarks by timestamp descending before applying `limit` so recently reopened older bookmarks are no longer hidden.
* Deduplicate symlinked files and folders across XBEL, KActivities, and VS Code extractors by canonical path, eliminating duplicate entries and double-favoriting.
* Narrowed default code-editor MIME types in `open_with_app.py` (removing `"application/*"` from VS Code defaults and parsing `MimeType=` from `.desktop` files) so VS Code no longer appears for `.pdf` files.

## [1.0.1] - 2026-12-20

### Added

* **CI Pipeline & Security Scanning**: Added GitHub Actions workflow (`.github/workflows/ci.yml` with `ruff`, `mypy`, `bandit`, `gitleaks`, Qt 6 `qmllint`, and `pytest --cov`), local `.githooks/pre-push` gate, `pyproject.toml`, `SECURITY.md`, and adversarial security tests (`tests/test_security.py`).
* **Red Error Banner**: Added `Kirigami.MessageType.Error` support in `main.qml` for `ZIP & Drag` limit and failure alerts.

### Changed & Fixed

* **Faster, Safer `ZIP & Drag`**: Switched `drag_export.py` to `ZIP_STORED` with strict **80 MB** and **2,000 files** limits and immediate cleanup on limit exceeded.
* Removed unused `xdg_cache_home` import in `vscode_logic/database_locator.py`.

## [1.0.0] - 2026-12-12

### Fixed

* Anchor `Open With`, context, and `Add` popup menus to the `fullRepresentation` host with mapped coordinates so `Open With` opens directly below the clicked button or at the right-click position instead of above the popup.

## [0.9.0] - 2026-12-12

### Added

* `Copy Content` context menu action for files (`--copy-content`), validating existence, UTF-8 text encoding, and a 5 MB safety limit.
* `Copy File List` context menu action for folders (`--copy-folder-files`), copying direct non-hidden file names as a single space-separated line (`file1.txt file2.txt`).
* Unit and CLI tests for clipboard content and folder file list actions (`tests/test_copy_path.py`, `tests/test_main_cli.py`).

### Fixed

* Block Pinned item reordering (up/down buttons and internal drag-and-drop) while a search query is active, showing a clear banner and status warning that clears automatically when search is emptied.

## [0.8.0] - 2026-12-11

### Added

* Modular QML architecture (`BackendClient.qml`, `RecentItemDelegate.qml`, `ItemMenus.qml`, `PinnedDropArea.qml`, and `itemUtils.js`).
* Centralized backend storage helpers (`utils/storage.py`) with XDG path resolution, atomic JSON writes (`flush`, `fsync`, `os.replace`), and safe absolute path validation.
* Dedicated `pinned_store.py` module and domain-based CLI dispatchers in `main.py`.
* Empty-state placeholders (`Kirigami.PlaceholderMessage`) across all tabs and expanded `pytest` coverage (`tests/test_storage.py`, `tests/test_pinned_store.py`, `tests/test_drag_export.py`).
* Architecture documentation (`docs/ARCHITECTURE.md`) and sanitized payload example (`docs/payload_example.json`).

### Fixed

* Scoped keyboard shortcuts (`Ctrl+F`, `↑`/`↓`, `Enter`, `Shift+Enter`, `Ctrl+1..5`, `F5`, `Escape`) to `fullRepresentation` with automatic search focus on open.
* Improved visual contrast and distinction of favorited items (gold left accent bar, `★` indicator, and highlighted star button).
* Removed obsolete `config.xml` and sanitized `src/contents/scripts/` of personal example files.

## [0.7.0] - 2026-12-05

### Added

* Curated **Pinned** tab for local files and folders, with file/folder picker dialogs, context-menu actions, drag-and-drop import/export, and manual ordering (drag or move up/down).
* Independent persistent storage (`pinned.json`) and configurable visibility (`show_pinned_tab`).
* Outgoing file drag (`text/uri-list`) from the Files and Pinned tabs while keeping the popup open.
* Temporary ZIP archive export (`ZIP & Drag`) for recent folders, excluding hidden items, common generated/dependency directories, and symbolic links, with 24-hour retention after accepted drops.
* Quick keyboard navigation and relative item details.

### Fixed

* Restored outgoing file dragging from the Files tab and exposed the General settings page in `contents/config/config.qml`.

## [0.6.0] - 2026-11-24

### Added

* Persistent configuration (`config.json` via `config_loader.py`) and Plasma 6 settings page (`configGeneral.qml`).
* Persistent usage history and favorites (`history.json` via `history.py`), relative XBEL timestamps, and **Most Used** tab ranked by frecency.
* Automatic terminal detection and CLI editor launch support (`terminal.py`, `--open-terminal`).
* MIME-type and directory filtering plus usage-based sorting in the **Open With** menu (`open_with_app.py`).
* VS Code database discovery cache with 1-hour TTL and `--force-refresh` (`database_locator.py`).
* Popup pin button (`Keep popup open`), `Escape` shortcut, right-click context menu, `--open-folder`, and responsive popup/settings layouts.
* Initial `pytest` suite covering parsers, blacklist, config, history, terminal, and `open_path`.

### Fixed

* Persisted `--add-app` entries in `apps.json`, preserved invalid JSON configs on read, validated item existence before opening, and copied SQLite `-wal`/`-shm` sidecars.
* Avoided accessing `tabBar` before `fullRepresentation` finished loading and respected all XDG base directories.

## [0.5.0-beta] - 2026-08-25

### Added

* Fuzzy search for quickly finding recent items within each tab.
* Double-click interaction for opening items with the default system handler.
* `Copy Path` functionality for copying the full path of an item.
* `Open With` menu for selecting applications to open items.
* Support for recent files, folders, and workspaces from VS Code-based editors.
* Support for multiple VS Code variants, including Code - OSS and VSCodium.
* KDE/XBEL recent items integration.
* Automatic discovery of VS Code database locations.
* Persistent application configuration through `apps.json`.

### Improved

* Improved interaction with recent items.
* Improved organization and presentation of recent files and directories.
* Improved VS Code integration and recent-item handling.

### Documentation

* Expanded project documentation.
* Added feature documentation to the README.
* Added development and implementation documentation.

### Notes

This is an early beta release. Features and behaviour may still change before the first stable release.

## [0.1.0] - 2026-08-06

### Added

* Initial public development release.
* KDE Plasma plasmoid for tracking recent files and directories.
* Recent items from KDE/XBEL history.
* Recent files, folders, and workspaces from VS Code-based editors.
* VS Code database discovery with support for multiple VS Code variants.
* Default system handler for opening items.
* `Open With` menu with configurable applications.
* Persistent `apps.json` configuration.
* Initial configuration and development documentation.

### Documentation

* Added project README.
* Added contribution guidelines.
* Added GPL-3.0 license.
* Added implementation roadmap and development documentation.
