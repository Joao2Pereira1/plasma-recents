"""Unit tests for the recents_service domain orchestration module."""

import json
from pathlib import Path
import sqlite3

import pytest

from history import load_history, set_item_alias
from pinned_store import add_pinned_file, list_pinned_items
from recents_service import (
    attach_pinned_metadata,
    collect_recent_payload,
    save_pinned_note,
    save_universal_note,
)


def test_collect_recent_payload_respects_params_and_uses_snapshot_cache(
    isolated_home: Path,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        "vscode_logic.extract_items.is_path_blacklisted",
        lambda _path, _excluded=None: False,
    )

    project_a = tmp_path / "proj_a"
    project_b = tmp_path / "proj_b"
    missing_c = tmp_path / "missing_c"
    project_a.mkdir()
    project_b.mkdir()

    db_path = tmp_path / "state.vscdb"
    entries = [
        {"folderUri": project_a.as_uri()},
        {"folderUri": missing_c.as_uri()},
        {"folderUri": project_b.as_uri()},
    ]
    with sqlite3.connect(db_path) as conn:
        conn.execute("CREATE TABLE ItemTable (key TEXT, value BLOB)")
        conn.execute(
            "INSERT INTO ItemTable (key, value) VALUES (?, ?)",
            (
                "history.recentlyOpenedPathsList",
                json.dumps({"entries": entries}).encode("utf-8"),
            ),
        )

    first = collect_recent_payload(
        limit=2,
        include_missing=True,
        db_override=str(db_path),
    )
    assert first["ok"] is True
    assert len(first["vscode"]) == 2
    assert first["vscode"][1]["exists"] is False

    # Second call with identical sources should hit snapshot cache.
    calls = {"xbel": 0}

    def fail_if_called(**_kwargs: object) -> tuple[list[object], list[object]]:
        calls["xbel"] += 1
        return [], []

    monkeypatch.setattr(
        "recents_service.get_xbel_recent_items", fail_if_called
    )
    second = collect_recent_payload(
        limit=2,
        include_missing=True,
        db_override=str(db_path),
    )
    assert calls["xbel"] == 0
    assert second["vscode"] == first["vscode"]


def test_save_universal_note_syncs_pinned_and_clears(
    isolated_home: Path, tmp_path: Path
) -> None:
    doc = tmp_path / "spec.md"
    doc.write_text("# spec", encoding="utf-8")
    assert add_pinned_file(str(doc))["ok"] is True

    saved = save_universal_note(
        str(doc), note="review API", due_date="2027-02-15"
    )
    assert saved["ok"] is True
    assert saved["note"] == "review API"
    assert saved["due_date"] == "2027-02-15"

    pinned_items = list_pinned_items()
    assert pinned_items[0]["note"] == "review API"
    assert pinned_items[0]["due_date"] == "2027-02-15"

    cleared = save_universal_note(str(doc), note="", due_date="")
    assert cleared["ok"] is True
    assert list_pinned_items()[0]["note"] == ""
    assert list_pinned_items()[0]["due_date"] == ""


def test_save_pinned_note_syncs_history_and_preserves_alias(
    isolated_home: Path, tmp_path: Path
) -> None:
    folder = tmp_path / "repo"
    folder.mkdir()
    assert add_pinned_file(str(folder))["ok"] is True
    assert set_item_alias(str(folder), "Core Repo")["ok"] is True

    res = save_pinned_note(str(folder), note="ship v1.7", due_date="2027-03-01")
    assert res["ok"] is True
    assert res["pinned"][0]["name"] == "Core Repo"
    assert res["pinned"][0]["alias"] == "Core Repo"
    assert res["pinned"][0]["note"] == "ship v1.7"
    assert res["pinned"][0]["due_date"] == "2027-03-01"

    history_notes = load_history()["notes"]
    assert history_notes[str(folder.resolve())] == {
        "note": "ship v1.7",
        "due_date": "2027-03-01",
    }

    bad = save_pinned_note(str(folder), note="x", due_date="not-a-date")
    assert bad["ok"] is False


def test_attach_pinned_metadata_enriches_aliases_and_notes(
    isolated_home: Path, tmp_path: Path
) -> None:
    target = tmp_path / "notes.txt"
    target.write_text("hi", encoding="utf-8")
    assert add_pinned_file(str(target))["ok"] is True
    assert set_item_alias(str(target), "Work Notes")["ok"] is True
    assert save_universal_note(str(target), note="check", due_date="")["ok"]

    enriched = attach_pinned_metadata({"ok": True, "pinned": list_pinned_items()})
    assert enriched["pinned"][0]["name"] == "Work Notes"
    assert enriched["pinned"][0]["note"] == "check"
