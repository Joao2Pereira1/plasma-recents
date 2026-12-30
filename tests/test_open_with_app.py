"""Tests for open_with_app module."""

import json
from pathlib import Path

import pytest

from open_with_app import (
    add_open_with_app,
    app_supports_path,
    apps_config_path,
    list_apps_for_path,
    open_containing_folder,
    open_path,
    read_open_with_apps,
    resolve_app_command,
    supports_mime_type,
    write_open_with_apps,
)


def test_resolve_app_command_defaults_to_xdg_open(
    isolated_home: Path,
) -> None:
    assert Path(resolve_app_command("")[0]).name == "xdg-open"
    assert Path(resolve_app_command("default")[0]).name == "xdg-open"
    assert Path(resolve_app_command("xdg-open")[0]).name == "xdg-open"


def test_resolve_app_command_handles_valid_binary(
    isolated_home: Path, tmp_path: Path
) -> None:
    fake_bin = tmp_path / "my-editor"
    fake_bin.write_text("#!/bin/sh\n", encoding="utf-8")
    fake_bin.chmod(0o755)

    # Single unregistered executable is allowed in free fallback.
    assert resolve_app_command(str(fake_bin)) == [str(fake_bin)]

    # Unregistered multi-arg command falls back safely to xdg-open.
    assert (
        Path(resolve_app_command(f"{fake_bin} --wait")[0]).name == "xdg-open"
    )

    # Multi-arg command registered in apps.json is preserved.
    write_open_with_apps(
        [{"name": "My Editor", "command": f"{fake_bin} --wait"}]
    )
    assert resolve_app_command("My Editor") == [str(fake_bin), "--wait"]


def test_read_open_with_apps_preserves_invalid_json(
    isolated_home: Path,
) -> None:
    cfg = apps_config_path()
    cfg.write_text("{invalid json", encoding="utf-8")

    apps = read_open_with_apps()
    assert apps == []
    assert cfg.exists()
    assert cfg.read_text(encoding="utf-8") == "{invalid json"


def test_add_open_with_app_persists_binary_and_desktop_entry(
    isolated_home: Path, tmp_path: Path
) -> None:
    fake_bin = tmp_path / "custom-ed"
    fake_bin.write_text("#!/bin/sh\n", encoding="utf-8")
    fake_bin.chmod(0o755)

    res = add_open_with_app(str(fake_bin), name="Custom Editor")
    assert res["ok"] is True
    assert any(app["name"] == "Custom Editor" for app in res["apps"])

    persisted = json.loads(apps_config_path().read_text(encoding="utf-8"))
    assert any(
        app["command"] == str(fake_bin) for app in persisted["apps"]
    )

    # Duplicate command should not create duplicate entry.
    res_dup = add_open_with_app(str(fake_bin))
    assert res_dup["ok"] is True
    assert res_dup["alreadyExists"] is True
    assert len(read_open_with_apps()) == len(persisted["apps"])

    fake_bin_2 = tmp_path / "desk-ed"
    fake_bin_2.write_text("#!/bin/sh\n", encoding="utf-8")
    fake_bin_2.chmod(0o755)
    desktop = tmp_path / "custom.desktop"
    desktop.write_text(
        f"[Desktop Entry]\nName=DeskEd\nExec={fake_bin_2} %F\n",
        encoding="utf-8",
    )
    res_desktop = add_open_with_app(str(desktop))
    assert res_desktop["ok"] is True
    assert res_desktop["name"] == "DeskEd"


def test_open_path_rejects_missing_and_empty_paths(
    isolated_home: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    empty_res = open_path("", "default")
    assert empty_res["ok"] is False

    missing_res = open_path(str(tmp_path / "missing.txt"), "default")
    assert missing_res["ok"] is False
    assert missing_res["missing"] is True
    assert "no longer exists" in missing_res["error"].lower()
    assert capsys.readouterr().out == ""


def test_open_path_and_containing_folder_spawn_process(
    isolated_home: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    launched: list[list[str]] = []

    def fake_popen(cmd: list[str], **_kwargs: object) -> None:
        launched.append(cmd)

    monkeypatch.setattr("open_with_app.subprocess.Popen", fake_popen)

    sample = tmp_path / "readme.md"
    sample.write_text("hi", encoding="utf-8")

    res = open_path(str(sample), "default")
    assert res["ok"] is True
    assert launched[-1][-1] == str(sample)

    folder_res = open_containing_folder(str(sample))
    assert folder_res["ok"] is True
    assert launched[-1][-1] == str(tmp_path)


def test_mime_filtering_and_directory_compatibility(
    isolated_home: Path, tmp_path: Path
) -> None:
    write_open_with_apps(
        [
            {"name": "VLC", "command": "/usr/bin/vlc", "mime_types": ["video/*"]},
            {
                "name": "Dolphin",
                "command": "/usr/bin/dolphin",
                "supports_directories": True,
            },
            {
                "name": "Kate",
                "command": "/usr/bin/kate",
                "mime_types": ["text/*"],
            },
        ]
    )

    video = tmp_path / "clip.mp4"
    video.write_text("v", encoding="utf-8")
    md = tmp_path / "readme.md"
    md.write_text("# hi", encoding="utf-8")
    folder = tmp_path / "proj"
    folder.mkdir()

    assert supports_mime_type({"mime_types": ["video/*"]}, "video/mp4")
    assert not supports_mime_type({"mime_types": ["video/*"]}, "text/plain")
    assert app_supports_path({"supports_directories": True}, folder)

    assert [a["name"] for a in list_apps_for_path(str(video))] == ["VLC"]
    assert [a["name"] for a in list_apps_for_path(str(md))] == ["Kate"]
    assert [a["name"] for a in list_apps_for_path(str(folder))] == ["Dolphin"]


def test_open_path_rejects_relative_and_option_paths(
    isolated_home: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    launched: list[list[str]] = []
    monkeypatch.setattr(
        "open_with_app.subprocess.Popen",
        lambda cmd, **_kw: launched.append(cmd),
    )

    assert open_path("relative/file.txt", "default")["ok"] is False
    assert open_path("-rf", "default")["ok"] is False

    tricky = tmp_path / "note 'quoted' $(id) café.txt"
    tricky.write_text("ok", encoding="utf-8")
    res = open_path(str(tricky), "default")
    assert res["ok"] is True
    assert launched[-1][-1] == str(tricky)


def test_vscode_does_not_match_pdf_even_with_legacy_config(
    isolated_home: Path, tmp_path: Path
) -> None:
    write_open_with_apps(
        [
            {
                "name": "Default System Handler",
                "command": "/usr/bin/xdg-open",
                "supports_directories": True,
                "mime_types": ["*/*"],
            },
            {
                "name": "VSCode",
                "command": "/usr/bin/code -r",
                "supports_directories": True,
                "mime_types": ["text/*", "application/*"],
            },
            {
                "name": "Okular",
                "command": "/usr/bin/okular",
            },
        ]
    )

    pdf = tmp_path / "manual.pdf"
    pdf.write_text("%PDF-1.4", encoding="utf-8")
    py_file = tmp_path / "script.py"
    py_file.write_text("print(1)\n", encoding="utf-8")

    pdf_apps = [app["name"] for app in list_apps_for_path(str(pdf))]
    assert "VSCode" not in pdf_apps
    assert "Okular" in pdf_apps
    assert "Default System Handler" in pdf_apps

    py_apps = [app["name"] for app in list_apps_for_path(str(py_file))]
    assert "VSCode" in py_apps
    assert "Okular" not in py_apps
