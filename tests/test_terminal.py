"""Tests for terminal detection, command building, and launching."""

from pathlib import Path

import pytest

from terminal import (
    build_terminal_command,
    detect_terminal,
    is_terminal_app,
    open_terminal,
)


def test_build_terminal_command_per_emulator() -> None:
    assert build_terminal_command("konsole", "/tmp/proj") == [
        "konsole",
        "--workdir",
        "/tmp/proj",
    ]
    assert build_terminal_command("kitty", "/tmp/proj", ["nvim", "a.py"]) == [
        "kitty",
        "--directory",
        "/tmp/proj",
        "nvim",
        "a.py",
    ]
    assert build_terminal_command("alacritty", "/tmp/proj", ["micro"]) == [
        "alacritty",
        "--working-directory",
        "/tmp/proj",
        "-e",
        "micro",
    ]
    assert build_terminal_command("foot", "/tmp/proj") == [
        "foot",
        "-D",
        "/tmp/proj",
    ]


def test_detect_terminal_prefers_configured_and_env(
    isolated_home: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    fake_term = tmp_path / "my-term"
    fake_term.write_text("#!/bin/sh\n", encoding="utf-8")
    fake_term.chmod(0o755)

    assert detect_terminal(str(fake_term)) == str(fake_term)

    monkeypatch.setenv("TERMINAL", str(fake_term))
    monkeypatch.setattr(
        "terminal.shutil.which",
        lambda name: None if name == "xdg-terminal-exec" else None,
    )
    assert detect_terminal() == str(fake_term)


def test_is_terminal_app_detects_cli_editors_and_flag() -> None:
    assert is_terminal_app({"terminal": True}, ["/usr/bin/custom"]) is True
    assert is_terminal_app(None, ["/usr/bin/nvim"]) is True
    assert is_terminal_app(None, ["/usr/bin/micro"]) is True
    assert is_terminal_app(None, ["/usr/bin/kate"]) is False


def test_open_terminal_resolves_parent_dir_for_files(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    launched: list[tuple[list[str], str | None]] = []

    def fake_popen(
        cmd: list[str], cwd: str | None = None, **_kwargs: object
    ) -> None:
        launched.append((cmd, cwd))

    monkeypatch.setattr("terminal.subprocess.Popen", fake_popen)
    monkeypatch.setattr("terminal.detect_terminal", lambda _cfg=None: "konsole")

    file_item = tmp_path / "notes.md"
    file_item.write_text("hello", encoding="utf-8")

    res = open_terminal(str(file_item))
    assert res["ok"] is True
    assert launched[0][1] == str(tmp_path)
    assert "--workdir" in launched[0][0]

    missing_res = open_terminal(str(tmp_path / "missing"))
    assert missing_res["ok"] is False
    assert missing_res["missing"] is True
