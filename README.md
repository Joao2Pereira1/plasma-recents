<div align="center">
  <h1>📁 Plasma Recents</h1>

  <a href="https://github.com/Joao2Pereira1/plasma-recents/actions/workflows/ci.yml">
    <img src="https://github.com/Joao2Pereira1/plasma-recents/actions/workflows/ci.yml/badge.svg" alt="CI">
  </a>
  <a href="https://kde.org/plasma-desktop/">
    <img src="https://img.shields.io/badge/KDE%20Plasma%206-1D99F3?style=for-the-badge&logo=kde&logoColor=white" alt="KDE Plasma 6">
  </a>
  <a href="https://www.python.org/">
    <img src="https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python">
  </a>
  <a href="https://store.kde.org/p/2369537">
    <img src="https://img.shields.io/badge/KDE%20Store-1D99F3?style=for-the-badge&logo=kde&logoColor=white" alt="KDE Store">
  </a>
  <a href="https://ko-fi.com/joao_pereira">
    <img src="https://img.shields.io/badge/Ko--fi-FF5E5B?style=for-the-badge&logo=ko-fi&logoColor=white" alt="Ko-fi">
  </a>
  <a href="https://www.paypal.com/donate/?hosted_button_id=TD3SCYXU5BTQY">
    <img src="https://img.shields.io/badge/PayPal-00457C?style=for-the-badge&logo=paypal&logoColor=white" alt="Donate with PayPal">
  </a>
</div>

Plasma Recents (`Pereira.RecentsTracker`) is a KDE Plasma 6 widget that provides **quick access** to recently opened files, folders, VS Code workspaces, frequently used items, and a curated Pinned list. It combines recent items from KDE and VS Code-based editors into a single, lightweight interface without running any background indexer.

## Screenshots

<table>
  <tr>
    <td align="center">
      <img src="screenshots/vscode_section.png" width="360" alt="VS Code tab"><br>
      <sub><b>VS Code</b> — Files, folders, and workspaces</sub>
    </td>
    <td align="center">
      <img src="screenshots/files_section.png" width="360" alt="Files tab"><br>
      <sub><b>Files</b> — Recent KDE/XBEL files with drag support</sub>
    </td>
  </tr>
  <tr>
    <td align="center">
      <img src="screenshots/folders_section.png" width="360" alt="Folders tab"><br>
      <sub><b>Folders</b> — Recent directories with ZIP &amp; Drag</sub>
    </td>
    <td align="center">
      <img src="screenshots/most_used_items_section.png" width="360" alt="Most Used tab"><br>
      <sub><b>Most Used</b> — Frecency-ranked items</sub>
    </td>
  </tr>
  <tr>
    <td align="center">
      <img src="screenshots/pinned_section.png" width="360" alt="Pinned tab"><br>
      <sub><b>Pinned</b> — Curated, manually ordered files &amp; folders</sub>
    </td>
    <td align="center">
      <img src="screenshots/favorite_item.png" width="360" alt="Favorited item"><br>
      <sub><b>Favorites</b> — High-contrast gold accent &amp; top pinning</sub>
    </td>
  </tr>
  <tr>
    <td align="center">
      <img src="screenshots/context_menu.png" width="360" alt="Context menu"><br>
      <sub><b>Context Menu</b> — Open, Terminal, Pin, and Copy actions</sub>
    </td>
    <td align="center">
      <img src="screenshots/open_with_menu.png" width="360" alt="Open With menu"><br>
      <sub><b>Open With</b> — MIME-filtered &amp; usage-sorted apps</sub>
    </td>
  </tr>
  <tr>
    <td align="center">
      <img src="screenshots/add_file-folder_to_pinned.png" width="360" alt="Add file or folder to Pinned"><br>
      <sub><b>Add to Pinned</b> — File &amp; folder picker menu</sub>
    </td>
    <td align="center">
      <img src="screenshots/plasmoid_settings.png" width="360" alt="Plasma 6 settings page"><br>
      <sub><b>Settings</b> — Plasma 6 General configuration page</sub>
    </td>
  </tr>
</table>

## Feature Demos

### Drag & Drop + Folder ZIP Export

Drag files directly from **Files** or **Pinned** into external apps, or use **ZIP & Drag** on folders to export a clean temporary archive.

<p align="center">
  <img src="screenshots/folder-files_drag_feature.gif" width="720" alt="Drag & Drop and Folder ZIP Export demo">
</p>

> Full-resolution video: [`folder-files_drag_feature.mp4`](screenshots/folder-files_drag_feature.mp4)

### Terminal Launch & Clipboard Actions (Path, Name, Content)

Open any item's directory in your detected terminal, or copy its path, name, file content, or folder file list directly to the clipboard.

<p align="center">
  <img src="screenshots/terminal_copy_path_name_content_features.gif" width="720" alt="Terminal launch and clipboard copy actions demo">
</p>

> Full-resolution video: [`terminal_copy_path_name_content_features.mp4`](screenshots/terminal_copy_path_name_content_features.mp4)

## Why Plasma Recents?

- 🪶 **Lightweight, no indexing** — unlike Baloo, it does not index your filesystem; it reads recent-item metadata directly from KDE (`recently-used.xbel`) and VS Code (`state.vscdb`).
- 📌 **Focused scope** — dedicated to **files, folders, and projects**, with an independent **Pinned** list and frecency-based **Most Used** tab.
- ⚡ **Quick actions & keyboard navigation** — open, *Open With* (MIME-filtered and usage-sorted), *Open in Terminal*, *Copy Path / Name / Content / File List*, *Favorites*, *Drag & Drop*, and full keyboard navigation.

## Features

- 📁 **Recent Files & Folders (`XBEL` + `kactivitymanagerd`)** — combines KDE's `recently-used.xbel` (sorted by timestamp before applying `limit`) with read-only copies of `kactivitymanagerd` to capture PDFs and files missed by XBEL, with canonical symlink deduplication, relative timestamps, and missing-item validation (`NOT FOUND` badge).
- 💻 **VS Code Integration** — tracks recent files, folders, and workspaces from VS Code, Insiders, Code - OSS, and VSCodium with cached database discovery (1-hour TTL) and SQLite `-wal`/`-shm` support.
- 🌿 **Git Repository & Branch Detection** — identifies `.git` repositories (including worktrees and submodules) directly from `.git/HEAD` without spawning `git`, showing `folder-git` icons and a compact branch badge.
- 🔥 **Most Used (Frecency)** — ranks items by combining access frequency and recency with exponential decay.
- ⭐ **Favorites** — star items to keep them at the top of their tab even if they age out of external history, highlighted with a high-contrast gold accent bar and star badge.
- 📌 **Pinned Files & Folders** — maintain a curated, manually ordered list of local files and folders in its own tab (`Add File…` / `Add Folder…`, context menu, external drop, and internal drag or `↑`/`↓` reordering with search-active protection).
- 📝 **Universal Notes & Deadlines (`Ctrl+E`)** — attach a short note and optional due date to any item across all 5 tabs (synced everywhere via `history.json`), shown in a clickable 2-line strip with automatic urgency colors (neutral `>3d` → amber `≤3d / Today` → red `Overdue`), flexible date input (`20`, `20/12`, `YYYY-MM-DD`), quick buttons (`Today`, `Tomorrow`, `+3d`, `+7d`), and one-click hover clear (`×`).
- 👁️ **Quick Preview (`Space`)** — press `Space` (configurable via `preview_shortcut`) or use **Preview** in the context menu to inspect text/code (up to 32 KB), rendered Markdown, images, folder contents, and optional PDF first-page previews via `pdftoppm`.
- 🏷️ **Local Aliases, Native Icons & Neutral Badges** — rename any item locally via **Rename (Alias)…** (searchable without renaming on disk), display native KDE/Breeze MIME icons alongside clean theme-neutral badges by default (colorful category/project badges remain opt-in via `colored_badges`).
- 🖱️ **Drag and Drop** — drag files directly from **Files** or **Pinned** to compatible applications, or use **ZIP & Drag** on folders to quickly export a clean temporary archive (`ZIP_STORED`, excluding hidden files, common generated/dependency directories, and symlinks; capped at **80 MB** / **2,000 files** with clear error alerts; retained for 24 hours after an accepted drop and cleaned up immediately if canceled).
- 📋 **Rich Clipboard Actions** — copy the item's full path (**Copy Path**, `Ctrl+Shift+C`), filename (**Copy Name**), UTF-8 text file content (**Copy Content**, up to 5 MB with binary detection), or a folder's file names as a single space-separated line (**Copy File List**, `Ctrl+Alt+C`).
- 📂 **Smart Open With & Edit in Terminal** — filters applications by MIME type (reading `MimeType=` from `.desktop` files and smart category defaults so code editors don't appear for `.pdf` files), sorts by usage frequency per file type, runs CLI editors inside your terminal, and offers a direct **Edit in Terminal** action.
- ⌨️ **Open in Terminal & Containing Folder** — automatically detects your terminal (`config.json`, `xdg-terminal-exec`, `$TERMINAL`, KDE settings, or installed fallback).
- 🔎 **Structured + Fuzzy Search & Inline Filters** — combine fuzzy search with `ext:`, `tipo:`/`type:`, `modificado:`/`modified:`, `projeto:`/`project:`, `has:note`/`tem:nota`, `has:due`/`tem:prazo`, and `-exclude`, plus inline Type and Time filter buttons and full keyboard navigation (`Ctrl+F`, `↑`/`↓`, `Enter`, `Shift+Enter`, `Ctrl+1`–`Ctrl+5`, `Ctrl+E`, `Space`, `F5`, `Escape`).
- ⚡ **Instant Optimistic UI** — favoriting, pinning, renaming aliases, editing notes/deadlines, and reordering Pinned items update immediately in memory with automatic rollback on error.
- ⚙️ **Plasma 6 Settings Page** — configure item limits, pagination, visible tabs, neutral/colored badges, excluded directories and file extensions (`excluded_extensions`), missing-item display, terminal, CLI editor, preview shortcut, auto-refresh interval, and custom `state.vscdb` path with live validation.

## Planned Features (Roadmap)

- **Modular Settings & Custom Shortcuts (`RF-113`, `RF-114`)** — split settings into **General**, **Exclusions**, and **Shortcuts** tabs with conflict detection, defaults reset, and `Delete` to unpin.
- **Expanded IDE Support (`RF-116`, `RF-119`)** — detect and open recent projects in their source IDE across VS Code forks (**Antigravity IDE**, **Cursor**, **Windsurf**) and later **Zed** / **JetBrains**.
- **Hide Items from Recent Lists (`RF-62`)** — locally hide specific paths from recent tabs without modifying KDE/VS Code history, with restore controls in **Exclusions**.
- **Multi-select & Batch Actions (`RF-61`)** — select multiple items (`Ctrl+Click` / `Shift+Click`) to batch-copy paths, toggle favorites, or pin/unpin files.
- **Permanent Folder ZIP Export (`RF-63`)** — save a recent folder as a permanent `.zip` archive to a chosen destination.
- **Performance & UX Polish** — `mtime`-indexed snapshot cache, popup reopen debounce, cross-tab search (*Found in other tabs*), temporary Undo toast, chronological date grouping, and backup/diagnostics.

## Dependencies

Plasma Recents uses only the Python 3 standard library (no third-party Python packages):

- **KDE Plasma 6** — required to run the plasmoid.
- **Python 3** — required by the backend scripts.
- **kpackagetool6** — used by `installer.sh` to install and upgrade the package.
- **wl-copy** (Wayland) or **xclip** (X11) — used for clipboard actions (Copy Path, Name, Content, and File List).
- **xdg-open** — used for the default system handler.
- **pdftoppm** *(optional)* — used for rendering the first page of PDFs in Quick Preview.

## Installation

Install `kpackagetool6` if it is not already available:

```bash
# Ubuntu / Debian
sudo apt install kpackagetool6

# Arch Linux
sudo pacman -S kpackagetool6

# Fedora
sudo dnf install kf6-kpackage
```

Clone the repository and run the installer:

```bash
git clone https://github.com/joao2pereira1/plasma-recents.git
cd plasma-recents
chmod +x installer.sh
./installer.sh
```

Then open the KDE Plasma widget explorer and add **Plasma Recents** to your panel or desktop.

## CLI

The backend exposes a JSON CLI for development and debugging (`python3 src/contents/scripts/main.py <command>`):

| Command                                                                | Function                                                                                    |
| ---------------------------------------------------------------------- | ------------------------------------------------------------------------------------------- |
| *(no arguments)*                                                       | Output the full JSON payload consumed by the QML frontend                                   |
| `--limit N`, `--include-missing`, `--db PATH`, `--force-refresh`       | Override config limits, missing-item visibility, VS Code DB path, or bypass discovery cache |
| `--list-dbs` / `--inspect-dbs`                                         | List or inspect detected VS Code `state.vscdb` databases                                    |
| `--list-apps [--for-path PATH]`                                        | List configured Open With apps (optionally MIME-filtered and usage-sorted for a path)       |
| `--apps-path` / `--add-app PATH [--app-name NAME]`                     | Show `apps.json` path or register an executable / `.desktop` entry                          |
| `--open PATH --app APP`                                                | Validate and open a path with an application                                                |
| `--open-folder PATH` / `--open-terminal PATH`                          | Open containing folder or terminal at the item's directory                                  |
| `--edit-in-terminal PATH`                                              | Open a file directly in a CLI editor inside the user's terminal                             |
| `--preview PATH`                                                       | Build a lightweight preview payload (text, Markdown, image, folder, or optional PDF page 1) |
| `--copy-path PATH`                                                     | Copy a path or label to the system clipboard                                                |
| `--copy-content PATH`                                                  | Copy a UTF-8 text file's content to the clipboard (max 5 MB)                                |
| `--copy-folder-files PATH`                                             | Copy direct non-hidden file names in a folder as a single space-separated line              |
| `--toggle-favorite PATH`                                               | Add or remove a path in `history.json` favorites                                            |
| `--set-alias PATH --alias NAME`                                        | Set or clear a local display alias in `history.json`                                        |
| `--set-note PATH --note TEXT --due-date YYYY-MM-DD`                    | Set or clear a universal note and optional due date in `history.json`                       |
| `--add-pinned PATH` / `--remove-pinned PATH` / `--reorder-pinned JSON` | Manage the independent `pinned.json` list                                                   |
| `--create-folder-zip PATH` / `--cleanup-drag-export TOKEN`             | Create or remove temporary ZIP archives for folder drag-and-drop                            |
| `--config-path` / `--get-config` / `--set-config JSON`                 | Inspect or update validated `config.json` settings                                          |

## Configuration and Data

All widget-owned files follow XDG base directories and are written atomically:

| Location                                                     | Purpose                                                                                                                                                                                  |
| ------------------------------------------------------------ | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `~/.config/recents-tracker-widget/config.json`               | Widget preferences (`max_items`, `page_size`, `show_missing_files`, `colored_badges`, `vscode_db_path`, `excluded_directories`, `excluded_extensions`, `show_*_tab`, `terminal`, `terminal_editor`, `preview_shortcut`, `refresh_interval`) |
| `~/.config/recents-tracker-widget/apps.json`                 | Applications available in **Open With**                                                                                                                                                  |
| `~/.config/recents-tracker-widget/history.json`              | Favorites, app usage counts, frecency timestamps, local `aliases`, and universal `notes` (`note` + `due_date`)                                                                           |
| `~/.config/recents-tracker-widget/pinned.json`               | Independent curated Pinned files and folders                                                                                                                                             |
| `~/.cache/recents-tracker-widget/vscode_installs_cache.json` | Cached VS Code database discovery (1-hour TTL)                                                                                                                                           |
| `~/.cache/recents-tracker-widget/drag-exports/`              | Private (`0700`) temporary folder ZIP exports (24-hour retention)                                                                                                                        |
| `~/.local/state/recent-tracker/widget.log`                   | Rotating diagnostic log (max 2 MB × 4 files, ~8 MB cap; override level with `RECENTS_TRACKER_LOG_LEVEL=DEBUG`)                                                                           |

## Development and Testing

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md), [CONTRIBUTING.md](CONTRIBUTING.md), and [SECURITY.md](SECURITY.md) for architecture details, contribution guidelines, and security practices.

```bash
# Activate local pre-push quality gate
git config core.hooksPath .githooks

# Run backend automated tests
pytest -v

# Validate QML syntax and bindings
qmllint src/contents/ui/*.qml src/contents/ui/components/*.qml src/contents/config/config.qml

# Preview the widget standalone
plasmoidviewer --applet Pereira.RecentsTracker
```

## License

This project is licensed under the GNU General Public License v3.0. See [LICENSE](LICENSE) for details.
