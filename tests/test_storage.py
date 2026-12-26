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


def test_validate_due_date_and_app_catalog() -> None:
    from app_catalog import APP_CATALOG, default_mimes_for_command
    from utils.storage import validate_due_date

    assert validate_due_date(None) == ("", None)
    assert validate_due_date("  ") == ("", None)
    assert validate_due_date("2027-01-20") == ("2027-01-20", None)
    bad_val, bad_err = validate_due_date("2027-02-30")
    assert bad_val == ""
    assert bad_err is not None

    assert "okular" in APP_CATALOG
    assert "application/pdf" in (
        default_mimes_for_command("/usr/bin/okular") or []
    )
    assert "application/pdf" not in (
        default_mimes_for_command("/usr/bin/code -r") or []
    )


def test_corrupt_json_is_archived_before_overwrite_and_warns(
    tmp_path: Path,
) -> None:
    from utils.storage import consume_storage_warnings

    consume_storage_warnings()
    broken = tmp_path / "history.json"
    broken.write_text("{corrupt!", encoding="utf-8")

    data, ok = read_json_file(broken)
    assert ok is False
    assert data is None
    read_warnings = consume_storage_warnings()
    assert any("Invalid JSON in 'history.json'" in w for w in read_warnings)

    assert write_json_atomic(broken, {"favorites": []}) is True
    archived = list(tmp_path.glob("history.corrupt.*.json"))
    assert len(archived) == 1
    assert archived[0].read_text(encoding="utf-8") == "{corrupt!"
    write_warnings = consume_storage_warnings()
    assert any("archived" in w for w in write_warnings)
