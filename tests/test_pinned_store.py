"""Tests for pinned_store persistence, migration, and reordering."""

import json
from pathlib import Path

from pinned_store import (
    add_pinned_file,
    list_pinned_items,
    load_pinned_files,
    pinned_files_path,
    remove_pinned_file,
    reorder_pinned_files,
    update_pinned_meta,
)


def test_add_dedupe_and_remove_pinned_files_and_folders(
    isolated_home: Path, tmp_path: Path
) -> None:
    doc = tmp_path / "notes.md"
    doc.write_text("# hi", encoding="utf-8")
    folder = tmp_path / "project"
    folder.mkdir()

    res_file = add_pinned_file(str(doc))
    assert res_file["ok"] is True
    assert res_file["added"] is True

    res_dup = add_pinned_file(str(doc))
    assert res_dup["ok"] is True
    assert res_dup["added"] is False

    res_dir = add_pinned_file(str(folder))
    assert res_dir["ok"] is True
    assert res_dir["added"] is True

    items = list_pinned_items()
    assert [(item["path"], item["kind"]) for item in items] == [
        (str(doc), "file"),
        (str(folder), "folder"),
    ]

    # Deleted pinned item remains listed as missing and can still be removed.
    doc.unlink()
    items_after = list_pinned_items()
    assert items_after[0]["exists"] is False

    rem = remove_pinned_file(str(doc))
    assert rem["ok"] is True
    assert rem["removed"] is True
    assert load_pinned_files() == [str(folder)]


def test_add_pinned_rejects_missing_path(
    isolated_home: Path, tmp_path: Path
) -> None:
    res = add_pinned_file(str(tmp_path / "missing.txt"))
    assert res["ok"] is False


def test_legacy_string_list_and_reordering(
    isolated_home: Path, tmp_path: Path
) -> None:
    file_a = tmp_path / "a.txt"
    file_b = tmp_path / "b.txt"
    file_a.write_text("a", encoding="utf-8")
    file_b.write_text("b", encoding="utf-8")

    pinned_files_path().write_text(
        json.dumps([str(file_a), str(file_b), str(file_a)]),
        encoding="utf-8",
    )

    assert load_pinned_files() == [str(file_a), str(file_b)]

    bad_order = reorder_pinned_files([str(file_a)])
    assert bad_order["ok"] is False

    good_order = reorder_pinned_files([str(file_b), str(file_a)])
    assert good_order["ok"] is True
    assert load_pinned_files() == [str(file_b), str(file_a)]


def test_update_pinned_meta_validates_due_date_and_survives_reorder(
    isolated_home: Path, tmp_path: Path
) -> None:
    doc = tmp_path / "guiao.pdf"
    other = tmp_path / "notes.txt"
    doc.write_text("%PDF", encoding="utf-8")
    other.write_text("n", encoding="utf-8")

    add_pinned_file(str(doc))
    add_pinned_file(str(other))

    bad_date = update_pinned_meta(str(doc), note="x", due_date="20/12/2026")
    assert bad_date["ok"] is False
    assert "yyyy-mm-dd" in bad_date["error"].lower()

    updated = update_pinned_meta(
        str(doc), note="rever parte 2 / conta jp", due_date="2026-12-25"
    )
    assert updated["ok"] is True
    assert updated["note"] == "rever parte 2 / conta jp"
    assert updated["due_date"] == "2026-12-25"

    reorder_pinned_files([str(other), str(doc)])
    items = list_pinned_items()
    assert items[1]["path"] == str(doc)
    assert items[1]["note"] == "rever parte 2 / conta jp"
    assert items[1]["due_date"] == "2026-12-25"

    missing_item = update_pinned_meta(str(tmp_path / "not-pinned.txt"), note="a")
    assert missing_item["ok"] is False
