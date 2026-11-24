"""Tests for open_with_app module."""

from pathlib import Path

from open_with_app import resolve_app_command


def test_resolve_app_command_defaults_to_xdg_open() -> None:
    assert resolve_app_command("") == ["/usr/bin/xdg-open"]
    assert resolve_app_command("default") == ["/usr/bin/xdg-open"]
    assert resolve_app_command("xdg-open") == ["/usr/bin/xdg-open"]


def test_resolve_app_command_handles_valid_binary(tmp_path: Path) -> None:
    fake_bin = tmp_path / "my-editor"
    fake_bin.write_text("#!/bin/sh\n", encoding="utf-8")
    fake_bin.chmod(0o755)

    assert resolve_app_command(f"{fake_bin} --wait") == [
        str(fake_bin),
        "--wait",
    ]
