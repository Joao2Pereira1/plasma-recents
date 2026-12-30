"""Adversarial security and repository hygiene tests."""

import json
from pathlib import Path
import re
import subprocess
import zipfile

import pytest

from utils.drag_export import create_folder_zip

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = REPO_ROOT / "src" / "contents" / "scripts"
BACKEND_CLIENT_QML = (
    REPO_ROOT / "src" / "contents" / "ui" / "components" / "BackendClient.qml"
)


def _qml_sh_quote(value: str) -> str:
    """Mirror BackendClient.qml shQuote() exactly."""
    return "'" + value.replace("'", "'\\''") + "'"


def test_backend_client_shquote_matches_tested_implementation() -> None:
    source = BACKEND_CLIENT_QML.read_text(encoding="utf-8")
    assert "return \"'\" + String(value).replace(/'/g, \"'\\\\''\") + \"'\"" in source


@pytest.mark.parametrize(
    "payload",
    [
        "/tmp/normal file.txt",
        "/tmp/$(touch /tmp/should_not_exist)",
        "/tmp/`id`",
        "/tmp/a'; echo INJECTED; #",
        '/tmp/double "quotes" $HOME',
        "/tmp/line1\nline2",
        "-rf /tmp/option-like",
        "/tmp/café 日本語 🚀.txt",
    ],
)
def test_shquote_prevents_shell_injection(payload: str) -> None:
    quoted = _qml_sh_quote(payload)
    proc = subprocess.run(
        ["bash", "-c", f"printf '%s' {quoted}"],
        capture_output=True,
        text=True,
        check=True,
    )
    assert proc.stdout == payload


def test_drag_export_blocks_nested_symlink_directory_traversal(
    isolated_home: Path, tmp_path: Path
) -> None:
    secret_dir = tmp_path / "outside_secret"
    secret_dir.mkdir()
    (secret_dir / "credentials.txt").write_text("top-secret", encoding="utf-8")

    proj = tmp_path / "project"
    nested = proj / "sub"
    nested.mkdir(parents=True)
    (nested / "ok.txt").write_text("safe", encoding="utf-8")
    (nested / "escape_dir").symlink_to(secret_dir)
    (nested / "escape_file.txt").symlink_to(secret_dir / "credentials.txt")

    res = create_folder_zip(str(proj))
    assert res["ok"] is True

    with zipfile.ZipFile(res["path"], "r") as zf:
        names = set(zf.namelist())
    assert "project/sub/ok.txt" in names
    assert all("credentials.txt" not in name for name in names)
    assert all("escape_dir" not in name for name in names)
    assert all("escape_file.txt" not in name for name in names)


def test_backend_never_uses_shell_true() -> None:
    for py_file in SCRIPTS_DIR.rglob("*.py"):
        content = py_file.read_text(encoding="utf-8")
        assert not re.search(r"\bshell\s*=\s*True\b", content), (
            f"Forbidden shell=True found in {py_file}"
        )


def test_src_and_docs_contain_no_personal_home_paths() -> None:
    pattern = re.compile(r"/home/[a-zA-Z0-9._-]+/")
    scan_dirs = [REPO_ROOT / "src", REPO_ROOT / "docs"]
    offenders: list[str] = []

    for base in scan_dirs:
        if not base.exists():
            continue
        for path in base.rglob("*"):
            if not path.is_file() or "__pycache__" in path.parts:
                continue
            if path.suffix in {".png", ".svg", ".jpg", ".gif", ".mp4", ".pyc"}:
                continue
            text = path.read_text(encoding="utf-8", errors="ignore")
            for match in pattern.findall(text):
                if match in {"/home/user/", "/home/username/"}:
                    continue
                offenders.append(f"{path.relative_to(REPO_ROOT)}: {match}")

    assert offenders == []


def test_metadata_json_has_required_plasma6_fields() -> None:
    metadata_path = REPO_ROOT / "src" / "metadata.json"
    data = json.loads(metadata_path.read_text(encoding="utf-8"))
    kplugin = data["KPlugin"]
    assert kplugin["Id"] == "Pereira.RecentsTracker"
    assert isinstance(kplugin["Version"], str) and kplugin["Version"].strip()
    assert data["X-Plasma-API-Minimum-Version"] == "6.0"
    assert data["KPackageStructure"] == "Plasma/Applet"


def test_markdown_preview_sanitizes_remote_images_without_modifying_file(
    tmp_path: Path,
) -> None:
    from utils.preview import build_item_preview

    original = (
        "# Notes\n"
        "![tracker](https://attacker.example/pixel.png)\n"
        "![](http://attacker.example/empty.gif)\n"
        '<img src="https://attacker.example/tag.png" width="1" />\n'
        "[normal link](https://example.com)\n"
    )
    md_file = tmp_path / "untrusted.md"
    md_file.write_text(original, encoding="utf-8")

    res = build_item_preview(str(md_file))
    assert res["ok"] is True
    assert res["kind"] == "markdown"
    assert "attacker.example" not in res["content"]
    assert "[image: tracker]" in res["content"]
    assert "[image]" in res["content"]
    assert "[normal link](https://example.com)" in res["content"]
    # Original file on disk must remain untouched.
    assert md_file.read_text(encoding="utf-8") == original


def test_resolve_app_command_blocks_unregistered_shells_and_flags(
    isolated_home: Path,
) -> None:
    from open_with_app import resolve_app_command

    for dangerous in ("sh -c id", "bash -c whoami", "sh", "bash"):
        resolved = resolve_app_command(dangerous)
        assert Path(resolved[0]).name == "xdg-open"


def test_storage_dirs_and_json_files_use_private_permissions(
    isolated_home: Path,
) -> None:
    import stat

    from utils.storage import (
        widget_cache_dir,
        widget_config_dir,
        write_json_atomic,
    )

    cfg_dir = widget_config_dir()
    cache_dir = widget_cache_dir()
    assert stat.S_IMODE(cfg_dir.stat().st_mode) == 0o700
    assert stat.S_IMODE(cache_dir.stat().st_mode) == 0o700

    json_file = cfg_dir / "secret_state.json"
    assert write_json_atomic(json_file, {"note": "private"}) is True
    assert stat.S_IMODE(json_file.stat().st_mode) == 0o600


def test_xbel_parser_skips_oversized_file(
    isolated_home: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from xbel_logic import extract_items as xbel_mod

    xbel_path = isolated_home / ".local" / "share" / "recently-used.xbel"
    xbel_path.parent.mkdir(parents=True, exist_ok=True)
    xbel_path.write_text("<xbel/>", encoding="utf-8")

    monkeypatch.setattr(xbel_mod, "MAX_XBEL_BYTES", 3)
    files, dirs = xbel_mod.get_xbel_recent_items(limit=10)
    assert files == []
    assert dirs == []
