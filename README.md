<div align="center">
  <h1>📁 Plasma Recents</h1>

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

Plasma Recents (`Pereira.RecentsTracker`) is a KDE Plasma 6 widget that provides **quick access** to recently opened files, folders, workspaces, frequently used items, and a curated Pinned list. It combines recent items from KDE and VS Code-based editors into a single, lightweight interface without running any background indexer.

<table>
  <tr>
    <td align="center">
      <img src="screenshots/vscode_tab.png" width="280" height="500">
    </td>
    <td align="center">
      <img src="screenshots/files_tab.png" width="280" height="500">
    </td>
  </tr>
  <tr>
    <td align="center">
      <img src="screenshots/horizontal_layout.png" width="500" height="300">
    </td>
    <td align="center">
      <img src="screenshots/search.png" width="500" height="300">
    </td>
  </tr>
</table>

## Demo

https://github.com/user-attachments/assets/5fa41cc4-5a32-432b-85d9-b61b0cc78817

## Why Plasma Recents?

- 🪶 **Lightweight, no indexing** — unlike Baloo, it does not index your filesystem; it reads recent-item metadata directly from KDE (`recently-used.xbel`) and VS Code (`state.vscdb`).
- 📌 **Focused scope** — dedicated to **files, folders, and projects**, with an independent **Pinned** list and frecency-based **Most Used** tab.
- ⚡ **Quick actions & keyboard navigation** — open, *Open With* (MIME-filtered and usage-sorted), *Open in Terminal*, *Copy Path*, *Favorites*, *Drag & Drop*, and full keyboard navigation.

## Features

- 📁 **Recent Files & Folders** — reads KDE's `recently-used.xbel` with relative timestamps and missing-item validation.
- 💻 **VS Code Integration** — tracks recent files, folders, and workspaces from VS Code, Insiders, Code - OSS, and VSCodium with cached database discovery.
- 🔥 **Most Used (Frecency)** — ranks items by combining access frequency and recency with exponential decay.
- ⭐ **Favorites** — star items to keep them at the top of their tab even if they age out of external history.
- 📌 **Pinned Files & Folders** — maintain a curated, manually ordered list of local files and folders in its own tab (`Add`, context menu, or drag-and-drop).
- 🖱️ **Drag and Drop** — drag files directly from **Files** or **Pinned** to compatible applications, or use **ZIP & Drag** on folders to export a clean temporary archive (excluding hidden files, common generated/dependency directories, and symlinks; retained for 24 hours after an accepted drop and cleaned up immediately if canceled).
- 📂 **Smart Open With** — filters applications by MIME type / directory support, sorts them by usage frequency per file type, and runs CLI editors (`nvim`, `vim`, `micro`, `nano`, etc.) inside your terminal emulator.
- ⌨️ **Open in Terminal & Containing Folder** — automatically detects your terminal (`config.json`, `xdg-terminal-exec`, `$TERMINAL`, KDE settings, or installed fallback).
- 🔎 **Fuzzy Search & Keyboard Shortcuts** — `Ctrl+F` to search, `↑`/`↓` to navigate, `Enter` to open, `Shift+Enter` to open containing folder, `Ctrl+1`–`Ctrl+5` to switch tabs, `F5` to force refresh, and `Escape` to clear search / close popup.
- ⚙️ **Plasma 6 Settings Page** — configure item limits, pagination, visible tabs, excluded directories, missing-item display, terminal, auto-refresh interval, and custom `state.vscdb` path directly in Plasma's widget settings.

## Dependencies

Plasma Recents uses only the Python 3 standard library (no third-party Python packages):

- **KDE Plasma 6** — required to run the plasmoid.
- **Python 3** — required by the backend scripts.
- **kpackagetool6** — used by `installer.sh` to install and upgrade the package.
- **wl-copy** (Wayland) or **xclip** (X11) — used for Copy Path.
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

| Command | Function |
| --- | --- |
| *(no arguments)* | Output the full JSON payload consumed by the QML frontend |
| `--limit N`, `--include-missing`, `--db PATH`, `--force-refresh` | Override config limits, missing-item visibility, VS Code DB path, or bypass discovery cache |
| `--list-dbs` / `--inspect-dbs` | List or inspect detected VS Code `state.vscdb` databases |
| `--list-apps [--for-path PATH]` | List configured Open With apps (optionally MIME-filtered and usage-sorted for a path) |
| `--apps-path` / `--add-app PATH [--app-name NAME]` | Show `apps.json` path or register an executable / `.desktop` entry |
| `--open PATH --app APP` | Validate and open a path with an application |
| `--open-folder PATH` / `--open-terminal PATH` | Open containing folder or terminal at the item's directory |
| `--copy-path PATH` | Copy a path or label to the system clipboard |
| `--toggle-favorite PATH` | Add or remove a path in `history.json` favorites |
| `--add-pinned PATH` / `--remove-pinned PATH` / `--reorder-pinned JSON` | Manage the independent `pinned.json` list |
| `--create-folder-zip PATH` / `--cleanup-drag-export TOKEN` | Create or remove temporary ZIP archives for folder drag-and-drop |
| `--config-path` / `--get-config` / `--set-config JSON` | Inspect or update validated `config.json` settings |

## Configuration and Data

All widget-owned files follow XDG base directories and are written atomically:

| Location | Purpose |
| --- | --- |
| `~/.config/recents-tracker-widget/config.json` | Widget preferences (`max_items`, `page_size`, `show_missing_files`, `vscode_db_path`, `excluded_directories`, `show_*_tab`, `terminal`, `refresh_interval`) |
| `~/.config/recents-tracker-widget/apps.json` | Applications available in **Open With** |
| `~/.config/recents-tracker-widget/history.json` | Favorites, app usage counts, and frecency timestamps |
| `~/.config/recents-tracker-widget/pinned.json` | Independent curated Pinned files and folders |
| `~/.cache/recents-tracker-widget/vscode_installs_cache.json` | Cached VS Code database discovery |
| `~/.cache/recents-tracker-widget/drag-exports/` | Private temporary folder ZIP exports (24-hour retention) |
| `~/.local/state/recent-tracker/widget.log` | Rotating diagnostic log (max 1 MB) |

## Development and Testing

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) and [CONTRIBUTING.md](CONTRIBUTING.md) for architecture details and contribution guidelines.

```bash
# Run backend automated tests
pytest -v

# Validate QML syntax and bindings
qmllint src/contents/ui/*.qml src/contents/ui/components/*.qml src/contents/config/config.qml

# Preview the widget standalone
plasmoidviewer --applet Pereira.RecentsTracker
```

## License

This project is licensed under the GNU General Public License v3.0. See [LICENSE](LICENSE) for details.
