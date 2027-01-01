"""Unit tests for the recents_service domain orchestration module."""

import json
from pathlib import Path
import sqlite3

import pytest

from history import load_history, set_item_alias
from pinned_store import add_pinned_file, list_pinned_items, update_pinned_meta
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


def test_collect_recent_payload_force_refresh_bypasses_snapshot_cache(
    isolated_home: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls = {"xbel": 0}

    def count_xbel(**_kwargs: object) -> tuple[list[object], list[object]]:
        calls["xbel"] += 1
        return [], []

    monkeypatch.setattr("recents_service.get_xbel_recent_items", count_xbel)
    monkeypatch.setattr(
        "recents_service.fetch_vscode_items",
        lambda **_kwargs: ([], []),
    )

    collect_recent_payload(force_refresh=False)
    assert calls["xbel"] == 1

    # Cache hit when force_refresh is False.
    collect_recent_payload(force_refresh=False)
    assert calls["xbel"] == 1

    # Cache bypassed when force_refresh is True.
    collect_recent_payload(force_refresh=True)
    assert calls["xbel"] == 2


def test_collect_recent_payload_surfaces_legacy_pinned_notes(
    isolated_home: Path,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    doc = tmp_path / "legacy.txt"
    doc.write_text("legacy", encoding="utf-8")
    assert add_pinned_file(str(doc))["ok"] is True
    assert (
        update_pinned_meta(
            str(doc), note="legacy note", due_date="2027-04-01"
        )["ok"]
        is True
    )

    monkeypatch.setattr(
        "recents_service.get_xbel_recent_items",
        lambda **_kwargs: ([], []),
    )
    monkeypatch.setattr(
        "recents_service.fetch_vscode_items",
        lambda **_kwargs: ([], []),
    )

    payload = collect_recent_payload(force_refresh=True)
    resolved = str(doc.resolve())
    assert payload["notes"][resolved] == {
        "note": "legacy note",
        "due_date": "2027-04-01",
    }
    assert payload["pinned"][0]["note"] == "legacy note"


def test_save_universal_note_invalid_due_date_does_not_modify_pinned(
    isolated_home: Path, tmp_path: Path
) -> None:
    doc = tmp_path / "report.txt"
    doc.write_text("ok", encoding="utf-8")
    assert add_pinned_file(str(doc))["ok"] is True
    assert (
        save_universal_note(str(doc), note="initial", due_date="2027-05-01")[
            "ok"
        ]
        is True
    )

    bad = save_universal_note(str(doc), note="changed", due_date="bad-date")
    assert bad["ok"] is False
    pinned_entry = list_pinned_items()[0]
    assert pinned_entry["note"] == "initial"
    assert pinned_entry["due_date"] == "2027-05-01"


def test_collect_recent_payload_filters_hidden_items_but_preserves_pinned(
    isolated_home: Path,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from config_loader import hide_item
    from history import load_history, toggle_favorite

    hidden_file = tmp_path / "hide_me.txt"
    visible_file = tmp_path / "keep_me.txt"
    hidden_file.write_text("h", encoding="utf-8")
    visible_file.write_text("v", encoding="utf-8")

    assert toggle_favorite(str(hidden_file))["ok"] is True
    assert add_pinned_file(str(hidden_file))["ok"] is True
    assert hide_item(str(hidden_file))["ok"] is True

    monkeypatch.setattr(
        "recents_service.get_xbel_recent_items",
        lambda **_kwargs: (
            [
                {
                    "name": hidden_file.name,
                    "path": str(hidden_file),
                    "exists": True,
                    "timestamp": 200,
                },
                {
                    "name": visible_file.name,
                    "path": str(visible_file),
                    "exists": True,
                    "timestamp": 100,
                },
            ],
            [],
        ),
    )
    monkeypatch.setattr(
        "recents_service.fetch_vscode_items",
        lambda **_kwargs: (
            [
                {
                    "name": hidden_file.name,
                    "path": str(hidden_file),
                    "kind": "file",
                    "exists": True,
                }
            ],
            [],
        ),
    )

    payload = collect_recent_payload(force_refresh=True)
    assert payload["vscode"] == []
    assert [item["path"] for item in payload["recent_files"]] == [
        str(visible_file)
    ]
    assert [item["path"] for item in payload["most_used"]] == [
        str(visible_file)
    ]
    # Pinned remains unaffected and favorite is preserved in history.json.
    assert [item["path"] for item in payload["pinned"]] == [
        str(hidden_file.resolve())
    ]
    assert str(hidden_file.resolve()) in load_history()["favorites"]
