# Security Policy

## Supported Versions

Security fixes are applied to the latest stable release line on `main`:

| Version | Supported |
| --- | --- |
| `1.6.x` | Yes |
| `< 1.6.0` | No |

## Reporting a Vulnerability

If you discover a security issue (for example, command injection, path traversal, unsafe temporary file handling, or unintended data exposure):

1. **Do not** open a public issue with exploit details.
2. Report it privately using GitHub Security Advisories (`Security` → `Advisories` → `Report a vulnerability`) on `Joao2Pereira1/plasma-recents`.
3. Include reproduction steps, affected file(s), and expected vs. actual behavior.

## Security Design Principles

Plasma Recents runs entirely locally on KDE Plasma 6 with the following safeguards:

- **No network access**: the widget never makes network requests or sends telemetry; remote image references in Markdown previews are neutralized in memory before rendering.
- **Read-only external sources**: VS Code `state.vscdb` (including `-wal`/`-shm`) is read from a temporary copy, and KDE's `recently-used.xbel` is never modified.
- **No shell execution in Python**: all `subprocess` calls pass explicit argument lists (`shell=False`); QML-to-CLI arguments are single-quote escaped via `BackendClient.shQuote()`.
- **Strict path validation**: target paths for opening, terminal launch, and clipboard content/folder reading must be absolute and cannot start with `-`.
- **Atomic JSON persistence**: `config.json`, `apps.json`, `history.json`, and `pinned.json` are written via temporary files (`flush`, `fsync`, `0600` permissions in `0700` widget directories, `os.replace`) and invalid JSON files are preserved on read.
- **Safe temporary ZIP exports (`ZIP & Drag`)**: archives are created in a private cache directory (`0700` dirs, `0600` files), skip hidden items, generated directories, and symbolic links, and enforce strict limits (**80 MB** and **2,000 files**) with automatic cleanup on failure or after 24 hours.

## Automated Security Checks

Every push and pull request is validated by:

- Adversarial security and hygiene tests in [tests/test_security.py](tests/test_security.py) and [tests/test_drag_export.py](tests/test_drag_export.py).
- Static analysis via **Ruff** (`S` rules), **Bandit**, and **Mypy** configured in [pyproject.toml](pyproject.toml).
- Secret scanning via **Gitleaks** in [.github/workflows/ci.yml](.github/workflows/ci.yml).
