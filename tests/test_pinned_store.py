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
