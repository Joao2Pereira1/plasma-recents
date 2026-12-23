"""Tests for history persistence, favorites, usage sorting, and frecency."""

import json
from pathlib import Path

from history import (
    apply_favorites,
    build_most_used_items,
    compute_frecency_score,
    history_path,
    load_history,
    record_app_usage,
    sort_apps_by_usage,
    toggle_favorite,
)


def test_load_history_preserves_invalid_json(isolated_home: Path) -> None:
    path = history_path()
    path.write_text("{corrupt", encoding="utf-8")

    data = load_history()
    assert data == {
        "app_usage": {},
        "favorites": [],
        "frecency": {},
        "aliases": {},
        "notes": {},
    }
    assert path.read_text(encoding="utf-8") == "{corrupt"


def test_toggle_favorite_and_apply_favorites(
    isolated_home: Path, tmp_path: Path
) -> None:
    file_a = tmp_path / "a.txt"
    file_b = tmp_path / "b.txt"
    fav_extra = tmp_path / "extra.txt"
    file_a.write_text("a", encoding="utf-8")
    file_b.write_text("b", encoding="utf-8")
    fav_extra.write_text("extra", encoding="utf-8")

    res1 = toggle_favorite(str(file_b))
    assert res1["ok"] is True
    assert res1["favorite"] is True

    toggle_favorite(str(fav_extra))

    items = [
        {"name": "a.txt", "path": str(file_a), "kind": "file", "exists": True},
        {"name": "b.txt", "path": str(file_b), "kind": "file", "exists": True},
    ]
    ordered = apply_favorites(
        items, load_history()["favorites"], expected_kind="file"
    )
    assert [item["path"] for item in ordered] == [
        str(file_b),
        str(fav_extra),
        str(file_a),
    ]
    assert ordered[0]["favorite"] is True
    assert ordered[2]["favorite"] is False

    res2 = toggle_favorite(str(file_b))
    assert res2["favorite"] is False


def test_record_and_sort_apps_by_usage(
    isolated_home: Path, tmp_path: Path
) -> None:
    md_file = tmp_path / "notes.md"
    md_file.write_text("# Hi", encoding="utf-8")

    record_app_usage(str(md_file), "/usr/bin/kate")
    record_app_usage(str(md_file), "/usr/bin/kate")
    record_app_usage(str(md_file), "/usr/bin/code -r")

    apps = [
        {"name": "Default", "command": "/usr/bin/xdg-open"},
        {"name": "VSCode", "command": "/usr/bin/code -r"},
        {"name": "Kate", "command": "/usr/bin/kate"},
    ]
    sorted_apps = sort_apps_by_usage(apps, str(md_file))
    assert [app["name"] for app in sorted_apps] == [
        "Kate",
        "VSCode",
        "Default",
    ]


def test_frecency_scoring_and_most_used(tmp_path: Path) -> None:
    now = 1_750_000_000
    recent_score = compute_frecency_score([now - 60], now=now)
    old_score = compute_frecency_score([now - 30 * 86400], now=now)
    assert recent_score > old_score

    file_a = tmp_path / "hot.py"
    file_b = tmp_path / "cold.py"
    file_a.write_text("1", encoding="utf-8")
    file_b.write_text("2", encoding="utf-8")

    ranked = build_most_used_items(
        [
            {"name": "cold.py", "path": str(file_b), "timestamp": now - 90000},
            {"name": "hot.py", "path": str(file_a), "timestamp": now - 60},
        ],
        [],
        {
            "favorites": [],
            "frecency": {str(file_a): [now - 120, now - 60]},
        },
        now=now,
    )
    assert [item["path"] for item in ranked] == [str(file_a), str(file_b)]
    persisted = json.loads(json.dumps(ranked))
    assert len(persisted) == 2


def test_set_and_apply_item_aliases(
    isolated_home: Path, tmp_path: Path
) -> None:
    from history import apply_aliases, set_item_alias

    proj = tmp_path / "codebase"
    proj.mkdir()

    res = set_item_alias(str(proj), "Projeto Principal")
    assert res["ok"] is True
    assert res["alias"] == "Projeto Principal"

    items = apply_aliases(
        [{"name": "codebase", "path": str(proj)}],
        load_history()["aliases"],
    )
    assert items[0]["name"] == "Projeto Principal"
    assert items[0]["original_name"] == "codebase"
    assert items[0]["alias"] == "Projeto Principal"

    cleared = set_item_alias(str(proj), "")
    assert cleared["ok"] is True
    assert cleared["alias"] == ""
    assert load_history()["aliases"] == {}


def test_set_and_apply_item_notes_with_validation_and_clear(
    isolated_home: Path, tmp_path: Path
) -> None:
    from history import apply_notes, set_item_note

    proj = tmp_path / "thesis"
    proj.mkdir()

    bad = set_item_note(str(proj), note="deliver", due_date="not-a-date")
    assert bad["ok"] is False

    saved = set_item_note(
        str(proj), note="  project delivery  ", due_date="2027-01-20"
    )
    assert saved["ok"] is True
    assert saved["note"] == "project delivery"
    assert saved["due_date"] == "2027-01-20"

    enriched = apply_notes(
        [{"name": "thesis", "path": str(proj)}],
        load_history()["notes"],
    )
    assert enriched[0]["note"] == "project delivery"
    assert enriched[0]["due_date"] == "2027-01-20"

    cleared = set_item_note(str(proj), note="", due_date="")
    assert cleared["ok"] is True
    assert load_history()["notes"] == {}
