"""Tests for clipboard helpers: path, file content, and folder file lists."""

from pathlib import Path
from typing import Any

import pytest

from utils import copy_path


def _mock_clipboard(
    monkeypatch: pytest.MonkeyPatch,
) -> list[dict[str, Any]]:
    captured: list[dict[str, Any]] = []

    monkeypatch.setattr(copy_path, "get_session_type", lambda: "wayland")
    monkeypatch.setattr(
        copy_path.shutil,
        "which",
        lambda tool: "/usr/bin/wl-copy" if tool == "wl-copy" else None,
    )

    def fake_run(command: list[str], **kwargs: Any) -> None:
        captured.append({"command": command, "input": kwargs.get("input")})

    monkeypatch.setattr(copy_path.subprocess, "run", fake_run)
    return captured


def test_copy_path_result_copies_exact_string(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    captured = _mock_clipboard(monkeypatch)
    result = copy_path.copy_path_result("/tmp/example.txt")
    assert result == {"ok": True, "path": "/tmp/example.txt"}
    assert captured == [
        {"command": ["wl-copy"], "input": "/tmp/example.txt"}
    ]


def test_copy_path_result_missing_tool_returns_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(copy_path, "get_session_type", lambda: "wayland")
    monkeypatch.setattr(copy_path.shutil, "which", lambda _tool: None)

    result = copy_path.copy_path_result("/tmp/example.txt")
    assert result["ok"] is False
    assert "no clipboard tool" in result["error"].lower()


def test_copy_file_content_copies_utf8_text(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    captured = _mock_clipboard(monkeypatch)
    note = tmp_path / "notes.txt"
    note.write_text("hello\nworld", encoding="utf-8")

    result = copy_path.copy_file_content_result(str(note))
    assert result["ok"] is True
    assert result["path"] == str(note)
    assert captured[0]["input"] == "hello\nworld"


def test_copy_file_content_rejects_missing_folder_empty_binary_and_large(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _mock_clipboard(monkeypatch)

    missing = copy_path.copy_file_content_result(str(tmp_path / "nope.txt"))
    assert missing["ok"] is False
    assert missing.get("missing") is True

    folder = tmp_path / "dir"
    folder.mkdir()
    folder_res = copy_path.copy_file_content_result(str(folder))
    assert folder_res["ok"] is False
    assert "not a file" in folder_res["error"].lower()

    empty_file = tmp_path / "empty.txt"
    empty_file.write_text("", encoding="utf-8")
    empty_res = copy_path.copy_file_content_result(str(empty_file))
    assert empty_res["ok"] is False
    assert "empty" in empty_res["error"].lower()

    binary_file = tmp_path / "image.bin"
    binary_file.write_bytes(b"\x89PNG\r\n\x00\x01")
    bin_res = copy_path.copy_file_content_result(str(binary_file))
    assert bin_res["ok"] is False
    assert "binary" in bin_res["error"].lower()

    large_file = tmp_path / "large.txt"
    large_file.write_text("abcdef", encoding="utf-8")
    large_res = copy_path.copy_file_content_result(
        str(large_file), max_bytes=3
    )
    assert large_res["ok"] is False
    assert "too large" in large_res["error"].lower()

    rel_res = copy_path.copy_file_content_result("relative.txt")
    assert rel_res["ok"] is False

    dash_res = copy_path.copy_file_content_result("-weird")
    assert dash_res["ok"] is False


def test_copy_folder_files_formats_space_separated_single_line(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    captured = _mock_clipboard(monkeypatch)
    folder = tmp_path / "project"
    folder.mkdir()
    (folder / "file2.txt").write_text("2", encoding="utf-8")
    (folder / "file1.txt").write_text("1", encoding="utf-8")
    (folder / ".hidden.txt").write_text("h", encoding="utf-8")
    (folder / "subdir").mkdir()

    result = copy_path.copy_folder_files_result(str(folder))
    assert result["ok"] is True
    assert result["count"] == 2
    assert result["text"] == "file1.txt file2.txt"
    assert "\n" not in result["text"]
    assert captured[0]["input"] == "file1.txt file2.txt"


def test_copy_folder_files_rejects_empty_missing_and_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _mock_clipboard(monkeypatch)

    missing = copy_path.copy_folder_files_result(str(tmp_path / "ghost"))
    assert missing["ok"] is False
    assert missing.get("missing") is True

    a_file = tmp_path / "single.txt"
    a_file.write_text("x", encoding="utf-8")
    not_dir = copy_path.copy_folder_files_result(str(a_file))
    assert not_dir["ok"] is False
    assert "not a folder" in not_dir["error"].lower()

    only_subdirs = tmp_path / "only_dirs"
    only_subdirs.mkdir()
    (only_subdirs / "nested").mkdir()
    (only_subdirs / ".env").write_text("SECRET=1", encoding="utf-8")
    empty_res = copy_path.copy_folder_files_result(str(only_subdirs))
    assert empty_res["ok"] is False
    assert "no files" in empty_res["error"].lower()


def test_copy_path_handles_clipboard_timeout(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import subprocess

    monkeypatch.setattr(copy_path, "get_session_type", lambda: "wayland")
    monkeypatch.setattr(
        copy_path.shutil,
        "which",
        lambda tool: "/usr/bin/wl-copy" if tool == "wl-copy" else None,
    )

    def raise_timeout(*_args: Any, **_kwargs: Any) -> None:
        raise subprocess.TimeoutExpired(cmd=["wl-copy"], timeout=5)

    monkeypatch.setattr(copy_path.subprocess, "run", raise_timeout)
    result = copy_path.copy_path_result("/tmp/example.txt")
    assert result["ok"] is False
    assert "failed to copy" in result["error"].lower()
