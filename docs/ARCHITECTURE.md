# Architecture — Plasma Recents

## Overview

**Plasma Recents** (`Pereira.RecentsTracker`) is a KDE Plasma 6 widget split strictly into two layers:

- **QML UI (`src/contents/ui/`)** — presentation, filtering, keyboard navigation, menus, drag-and-drop, and settings UI.
- **Python 3 Backend (`src/contents/scripts/`)** — stdlib-only CLI responsible for reading external history databases, validating paths, atomic JSON persistence, and spawning external applications/terminals.

```text
KDE Plasma 6
   │
   ├── src/contents/ui/main.qml           (orchestrator, tabs, shortcuts)
   ├── src/contents/ui/configGeneral.qml  (Plasma 6 settings page)
   ├── src/contents/ui/js/itemUtils.js    (fuzzy search, timestamps, kinds)
   └── src/contents/ui/components/
        ├── BackendClient.qml             (DataSource JSON-over-CLI bridge)
        ├── RecentItemDelegate.qml        (item card, drag handle, actions)
        ├── ItemMenus.qml                 (Open With, context menu, dialogs)
        ├── PinnedDropArea.qml            (drop import & pinned reordering)
        └── PlasmoidIcon.qml              (panel icon)
             │
             │  python3 main.py <args>  (JSON on stdout)
             ▼
   src/contents/scripts/main.py           (CLI parser & domain dispatchers)
        ├── utils/storage.py              (XDG paths, atomic JSON, validation)
        ├── utils/blacklist.py            (system + user excluded directories)
        ├── utils/copy_path.py            (Wayland/X11 clipboard helper)
        ├── utils/drag_export.py          (private temporary folder ZIPs)
        ├── config_loader.py              (config.json validation & defaults)
        ├── history.py                    (history.json: favorites, usage, frecency)
        ├── pinned_store.py               (pinned.json: curated files & folders)
        ├── open_with_app.py              (apps.json, MIME filtering, launching)
        ├── terminal.py                   (terminal detection & CLI editors)
        ├── vscode_logic/                 (registry, cached DB locator, SQLite reader)
        └── xbel_logic/                   (KDE recently-used.xbel parser)
```

## Persistent Data Layout (XDG)

External sources (`state.vscdb`, `recently-used.xbel`) are strictly **read-only**. VS Code's SQLite database is always copied to a temporary directory (including `-wal` and `-shm` sidecars) before querying.

All widget-owned JSON files are written atomically via `utils/storage.py:write_json_atomic()` (temp file in same directory → `flush()` → `os.fsync()` → `os.replace()`). Invalid JSON files are logged and never deleted.

| Path | Responsibility |
|---|---|
| `$XDG_CONFIG_HOME/recents-tracker-widget/config.json` | User settings (`max_items`, `page_size`, tab visibility, overrides) |
| `$XDG_CONFIG_HOME/recents-tracker-widget/apps.json` | Applications for **Open With** (including `mime_types`, `supports_directories`, `terminal`) |
| `$XDG_CONFIG_HOME/recents-tracker-widget/history.json` | Favorites, per-extension application usage counts, and frecency timestamps |
| `$XDG_CONFIG_HOME/recents-tracker-widget/pinned.json` | Curated independent Pinned list (ordered files and folders) |
| `$XDG_CACHE_HOME/recents-tracker-widget/vscode_installs_cache.json` | Cached VS Code `state.vscdb` discovery results (1-hour TTL) |
| `$XDG_CACHE_HOME/recents-tracker-widget/drag-exports/` | Private (`0700`) temporary folder ZIP archives (24-hour retention) |
| `$XDG_STATE_HOME/recent-tracker/widget.log` | Rotating diagnostic log (max 1 MB) |

See [payload_example.json](./payload_example.json) for a sample default JSON payload returned by `python3 src/contents/scripts/main.py`.

## Extending the Project

- **Add a VS Code variant**: add one entry to `VSCODE_REGISTRY` in `src/contents/scripts/vscode_logic/vscode_registry.py`.
- **Add a CLI action**: implement logic in its domain module, wire it in a dispatcher in `src/contents/scripts/main.py`, and call it through `BackendClient.callJson()` from QML.
- **Verify changes**:
  ```bash
  pytest -v
  qmllint src/contents/ui/*.qml src/contents/ui/components/*.qml src/contents/config/config.qml
  ```
