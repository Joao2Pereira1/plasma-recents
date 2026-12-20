"""Tests for vscode_logic.extract_items."""

import json
import sqlite3
from pathlib import Path

import pytest

from vscode_logic.extract_items import (
    decode_value,
    dedupe,
    extract_items_from_json,
    fetch_vscode_items,
    find_recent,
    uri_to_path,
)


def test_uri_to_path_handles_file_uris_and_dicts() -> None:
    assert uri_to_path("file:///tmp/my%20file.txt") == "/tmp/my file.txt"
    assert (
        uri_to_path({"scheme": "file", "fsPath": "/tmp/demo"}) == "/tmp/demo"
    )
    assert uri_to_path({"scheme": "vscode-remote", "path": "/x"}) is None
    assert uri_to_path("") is None


def test_decode_value_supports_bytes_and_str() -> None:
    assert decode_value(b'{"entries": []}') == '{"entries": []}'
    assert decode_value("hello") == "hello"


def test_extract_items_from_json_parses_entries(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(
        "vscode_logic.extract_items.is_path_blacklisted",
        lambda path, _excluded=None: path == "/tmp/ignored.txt",
    )
    project_dir = tmp_path / "demo_project"
    project_dir.mkdir()
    raw = json.dumps(
        {
            "entries": [
                {"folderUri": project_dir.as_uri()},
                {"fileUri": "file:///tmp/ignored.txt"},
            ]
        }
    )

    items = extract_items_from_json(raw, "VSCode")
    assert len(items) == 1
    assert items[0]["name"] == "demo_project"
    assert items[0]["path"] == str(project_dir)
    assert items[0]["kind"] == "folder"


def test_dedupe_preserves_first_occurrence() -> None:
    items = [
        {"path": "/a", "name": "first"},
        {"path": "/b", "name": "second"},
        {"path": "/a", "name": "duplicate"},
    ]
    result = dedupe(items)
    assert [entry["name"] for entry in result] == ["first", "second"]


def test_find_recent_reads_sqlite_database(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(
        "vscode_logic.extract_items.is_path_blacklisted",
        lambda _path, _excluded=None: False,
    )
    existing_dir = tmp_path / "repo"
    existing_dir.mkdir()
    missing_file = tmp_path / "deleted.py"

    db_path = tmp_path / "state.vscdb"
    payload = json.dumps(
        {
            "entries": [
                {"folderUri": existing_dir.as_uri()},
                {"fileUri": missing_file.as_uri()},
            ]
        }
    )
    with sqlite3.connect(db_path) as conn:
        conn.execute("CREATE TABLE ItemTable (key TEXT, value BLOB)")
        conn.execute(
            "INSERT INTO ItemTable (key, value) VALUES (?, ?)",
            ("history.recentlyOpenedPathsList", payload.encode("utf-8")),
        )

    result = find_recent(
        limit=10, include_missing=False, db_override=str(db_path)
    )
    assert result["ok"] is True
    assert len(result["items"]) == 1
    assert result["items"][0]["path"] == str(existing_dir)

    with_missing = find_recent(
        limit=10, include_missing=True, db_override=str(db_path)
    )
    assert len(with_missing["items"]) == 2
    assert any(item["exists"] is False for item in with_missing["items"])
    assert any(item["exists"] is True for item in with_missing["items"])


def test_fetch_vscode_items_reports_missing_override(tmp_path: Path) -> None:
    missing_db = tmp_path / "nonexistent.vscdb"
    items, errors = fetch_vscode_items(
        limit=10, include_missing=False, db_override=str(missing_db)
    )
    assert items == []
    assert len(errors) == 1
    assert "not found" in errors[0].lower()


def test_dedupe_collapses_symlinks_and_excludes_extensions(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    deep = tmp_path / "deep" / "nested" / "project"
    deep.mkdir(parents=True)
    short = tmp_path / "proj"
    short.symlink_to(deep)

    deduped = dedupe(
        [
            {"name": "project", "path": str(deep), "kind": "folder"},
            {"name": "proj", "path": str(short), "kind": "folder"},
        ]
    )
    assert len(deduped) == 1
    assert deduped[0]["path"] == str(short)

    monkeypatch.setattr(
        "vscode_logic.extract_items.is_path_blacklisted",
        lambda _path, _excluded=None: False,
    )
    payload = json.dumps(
        {
            "entries": [
                {"fileUri": (deep / "image.png").as_uri()},
                {"fileUri": (deep / "main.py").as_uri()},
            ]
        }
    )
    extracted = extract_items_from_json(
        payload, "Code", excluded_extensions=[".png"]
    )
    assert [item["name"] for item in extracted] == ["main.py"]
