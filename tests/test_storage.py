"""Tests for utils.storage atomic JSON I/O and path validation."""

from pathlib import Path

from utils.storage import (
    read_json_file,
    validate_safe_target_path,
    write_json_atomic,
)


def test_write_json_atomic_writes_and_leaves_no_temp_files(
    tmp_path: Path,
) -> None:
    target = tmp_path / "nested" / "state.json"
    assert write_json_atomic(target, {"key": "valor", "count": 2}) is True

    data, ok = read_json_file(target)
    assert ok is True
    assert data == {"key": "valor", "count": 2}

    assert write_json_atomic(target, {"key": "updated"}) is True
    updated, ok2 = read_json_file(target)
    assert ok2 is True
    assert updated == {"key": "updated"}

    leftover = [p for p in target.parent.iterdir() if p.suffix == ".tmp"]
    assert leftover == []


def test_read_json_file_preserves_invalid_json(tmp_path: Path) -> None:
    broken = tmp_path / "broken.json"
    broken.write_text("{not valid", encoding="utf-8")

    data, ok = read_json_file(broken)
    assert ok is False
    assert data is None
    assert broken.read_text(encoding="utf-8") == "{not valid"


def test_validate_safe_target_path_rejects_unsafe_inputs(
    tmp_path: Path,
) -> None:
    for bad in ("", "   ", "relative/file.txt", "-rf", "--exec=/bin/sh"):
        resolved, error = validate_safe_target_path(bad)
        assert resolved is None
        assert error is not None

    special = tmp_path / "it's $(ok) café.md"
    resolved, error = validate_safe_target_path(str(special))
    assert error is None
    assert resolved == special
