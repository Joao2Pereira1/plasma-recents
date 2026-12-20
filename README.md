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

- 📁 **Recent Files & Folders** — reads KDE's `recently-used.xbel` with relative timestamps and missing-item validation (`NOT FOUND` badge).
- 💻 **VS Code Integration** — tracks recent files, folders, and workspaces from VS Code, Insiders, Code - OSS, and VSCodium with cached database discovery (1-hour TTL) and SQLite `-wal`/`-shm` support.
- 🔥 **Most Used (Frecency)** — ranks items by combining access frequency and recency with exponential decay.
- ⭐ **Favorites** — star items to keep them at the top of their tab even if they age out of external history, highlighted with a high-contrast gold accent bar and star badge.
- 📌 **Pinned Files & Folders** — maintain a curated, manually ordered list of local files and folders in its own tab (`Add File…` / `Add Folder…`, context menu, external drop, and internal drag or `↑`/`↓` reordering with search-active protection).
- 🖱️ **Drag and Drop** — drag files directly from **Files** or **Pinned** to compatible applications, or use **ZIP & Drag** on folders to quickly export a clean temporary archive (`ZIP_STORED`, excluding hidden files, common generated/dependency directories, and symlinks; capped at **80 MB** / **2,000 files** with clear error alerts; retained for 24 hours after an accepted drop and cleaned up immediately if canceled).
- 📋 **Rich Clipboard Actions** — copy the item's full path (**Copy Path**), filename (**Copy Name**), UTF-8 text file content (**Copy Content**, up to 5 MB with binary detection), or a folder's file names as a single space-separated line (**Copy File List**, e.g. `file1.txt file2.txt`).
- 📂 **Smart Open With** — filters applications by MIME type / directory support, sorts them by usage frequency per file type, and runs CLI editors (`nvim`, `vim`, `micro`, `nano`, etc.) inside your terminal emulator.
- ⌨️ **Open in Terminal & Containing Folder** — automatically detects your terminal (`config.json`, `xdg-terminal-exec`, `$TERMINAL`, KDE settings, or installed fallback).
- 🔎 **Fuzzy Search & Keyboard Shortcuts** — `Ctrl+F` (and auto-focus on popup open) to search with live match counter (`N / total`), `↑`/`↓` to navigate, `Enter` to open, `Shift+Enter` to open containing folder, `Ctrl+1`–`Ctrl+5` to switch tabs, `F5` to force refresh, and `Escape` to clear search or close the popup.
- ⚙️ **Plasma 6 Settings Page** — configure item limits, pagination, visible tabs (with guard against hiding all tabs), excluded directories, missing-item display, terminal, auto-refresh interval, and custom `state.vscdb` path with live validation.

## Planned Features (Roadmap)

- **Multi-select & Batch Actions** — select multiple items (`Ctrl+Click` / `Shift+Click`) to batch-copy paths, toggle favorites, or pin/unpin files.
- **Hide Items from Recent Lists** — locally hide specific paths from recent tabs without modifying KDE/VS Code history, with restore controls in settings.
- **Permanent Folder ZIP Export (`Export ZIP…`)** — save a recent folder as a permanent `.zip` archive to a chosen destination.
- **Git Repository Status** — display the current branch (reading `.git/HEAD` directly) and on-demand working tree / remote ahead-behind status for project folders.
- **KDE MIME Icons, Rich Tooltips & Date Grouping** — theme MIME icons per file type, file metadata tooltips (size & modification date), chronological date groups (*Today*, *Yesterday*, *This week*), and configurable row density (*Compact* / *Comfortable*).
- **Backup, Diagnostics & Corrupted JSON Recovery** — archive invalid JSON files with UI warning instead of overwriting, export/import widget data, and copy a diagnostic version/database report.

## Dependencies

Plasma Recents uses only the Python 3 standard library (no third-party Python packages):

- **KDE Plasma 6** — required to run the plasmoid.
- **Python 3** — required by the backend scripts.
- **kpackagetool6** — used by `installer.sh` to install and upgrade the package.
- **wl-copy** (Wayland) or **xclip** (X11) — used for clipboard actions (Copy Path, Name, Content, and File List).
- **xdg-open** — used for the default system handler.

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
| `--copy-path PATH`                                                     | Copy a path or label to the system clipboard                                                |
| `--copy-content PATH`                                                  | Copy a UTF-8 text file's content to the clipboard (max 5 MB)                                |
| `--copy-folder-files PATH`                                             | Copy direct non-hidden file names in a folder as a single space-separated line              |
| `--toggle-favorite PATH`                                               | Add or remove a path in `history.json` favorites                                            |
| `--add-pinned PATH` / `--remove-pinned PATH` / `--reorder-pinned JSON` | Manage the independent `pinned.json` list                                                   |
| `--create-folder-zip PATH` / `--cleanup-drag-export TOKEN`             | Create or remove temporary ZIP archives for folder drag-and-drop                            |
| `--config-path` / `--get-config` / `--set-config JSON`                 | Inspect or update validated `config.json` settings                                          |

## Configuration and Data

All widget-owned files follow XDG base directories and are written atomically:

| Location                                                     | Purpose                                                                                                                                                     |
| ------------------------------------------------------------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `~/.config/recents-tracker-widget/config.json`               | Widget preferences (`max_items`, `page_size`, `show_missing_files`, `vscode_db_path`, `excluded_directories`, `show_*_tab`, `terminal`, `refresh_interval`) |
| `~/.config/recents-tracker-widget/apps.json`                 | Applications available in **Open With**                                                                                                                     |
| `~/.config/recents-tracker-widget/history.json`              | Favorites, app usage counts, and frecency timestamps                                                                                                        |
| `~/.config/recents-tracker-widget/pinned.json`               | Independent curated Pinned files and folders                                                                                                                |
| `~/.cache/recents-tracker-widget/vscode_installs_cache.json` | Cached VS Code database discovery                                                                                                                           |
| `~/.cache/recents-tracker-widget/drag-exports/`              | Private temporary folder ZIP exports (24-hour retention)                                                                                                    |
| `~/.local/state/recent-tracker/widget.log`                   | Rotating diagnostic log (max 1 MB)                                                                                                                          |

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
