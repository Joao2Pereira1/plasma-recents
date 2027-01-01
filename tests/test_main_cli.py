"""Tests for the main CLI entrypoint."""

import json
import sqlite3
from pathlib import Path

import pytest

from main import main


def test_empty_open_argument_returns_error(
    isolated_home: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    exit_code = main(["--open", ""])
    assert exit_code == 1
    payload = json.loads(capsys.readouterr().out)
    assert payload["ok"] is False
    assert "no path" in payload["error"].lower()


def test_default_mode_applies_limit_db_and_include_missing(
    isolated_home: Path,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setattr(
        "vscode_logic.extract_items.is_path_blacklisted",
        lambda _path, _excluded=None: False,
    )

    project_a = tmp_path / "proj_a"
    project_b = tmp_path / "proj_b"
    project_a.mkdir()
    missing_c = tmp_path / "missing_c"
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

    exit_code = main(
        ["--db", str(db_path), "--limit", "2", "--include-missing"]
    )
    assert exit_code == 0
    payload = json.loads(capsys.readouterr().out)
    assert len(payload["vscode"]) == 2
    assert payload["vscode"][1]["exists"] is False


def test_copy_path_empty_returns_json_error(
    isolated_home: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    exit_code = main(["--copy-path", ""])
    assert exit_code == 1
    payload = json.loads(capsys.readouterr().out)
    assert payload["ok"] is False


def test_config_cli_get_and_set_updates_default_payload(
    isolated_home: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert main(["--set-config", '{"max_items": 12, "show_vscode_tab": false}']) == 0
    set_payload = json.loads(capsys.readouterr().out)
    assert set_payload["ok"] is True
    assert set_payload["config"]["max_items"] == 12

    assert main(["--get-config"]) == 0
    get_payload = json.loads(capsys.readouterr().out)
    assert get_payload["config"]["show_vscode_tab"] is False

    assert main([]) == 0
    default_payload = json.loads(capsys.readouterr().out)
    assert default_payload["config"]["max_items"] == 12


def test_toggle_favorite_cli(
    isolated_home: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    note = tmp_path / "todo.md"
    note.write_text("x", encoding="utf-8")

    assert main(["--toggle-favorite", str(note)]) == 0
    res = json.loads(capsys.readouterr().out)
    assert res["ok"] is True
    assert res["favorite"] is True


def test_pinned_and_drag_export_cli_end_to_end(
    isolated_home: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    file_a = tmp_path / "alpha.txt"
    dir_b = tmp_path / "beta"
    file_a.write_text("a", encoding="utf-8")
    dir_b.mkdir()
    (dir_b / "inside.txt").write_text("b", encoding="utf-8")

    assert main(["--add-pinned", str(file_a), "--add-pinned", str(dir_b)]) == 0
    added = json.loads(capsys.readouterr().out)
    assert added["ok"] is True
    assert added["added_count"] == 2

    order_json = json.dumps([str(dir_b), str(file_a)])
    assert main(["--reorder-pinned", order_json]) == 0
    reordered = json.loads(capsys.readouterr().out)
    assert [p["path"] for p in reordered["pinned"]] == [str(dir_b), str(file_a)]

    assert main(["--remove-pinned", str(file_a)]) == 0
    removed = json.loads(capsys.readouterr().out)
    assert removed["ok"] is True
    assert len(removed["pinned"]) == 1

    assert main(["--create-folder-zip", str(dir_b)]) == 0
    zip_res = json.loads(capsys.readouterr().out)
    assert zip_res["ok"] is True
    assert Path(zip_res["path"]).is_file()

    assert main(["--cleanup-drag-export", zip_res["token"]]) == 0
    clean_res = json.loads(capsys.readouterr().out)
    assert clean_res["ok"] is True
    assert not Path(zip_res["path"]).exists()


def test_copy_content_and_folder_files_cli(
    isolated_home: Path,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    copied: list[str] = []

    def fake_copy_text(text: str, _label: str) -> None:
        copied.append(text)
        return None

    monkeypatch.setattr(
        "utils.copy_path._copy_text_to_clipboard", fake_copy_text
    )

    folder = tmp_path / "docs"
    folder.mkdir()
    f1 = folder / "a.txt"
    f2 = folder / "b.txt"
    f1.write_text("line one\nline two", encoding="utf-8")
    f2.write_text("second", encoding="utf-8")

    assert main(["--copy-content", str(f1)]) == 0
    content_res = json.loads(capsys.readouterr().out)
    assert content_res["ok"] is True
    assert copied[-1] == "line one\nline two"

    assert main(["--copy-folder-files", str(folder)]) == 0
    list_res = json.loads(capsys.readouterr().out)
    assert list_res["ok"] is True
    assert list_res["count"] == 2
    assert list_res["text"] == "a.txt b.txt"
    assert copied[-1] == "a.txt b.txt"


def test_edit_in_terminal_cli(
    isolated_home: Path,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    note = tmp_path / "file.py"
    note.write_text("x = 1\n", encoding="utf-8")

    monkeypatch.setattr(
        "main.edit_in_terminal",
        lambda target, **_kw: {
            "ok": True,
            "editor": "micro",
            "command": ["konsole", "-e", "micro", target],
        },
    )

    assert main(["--edit-in-terminal", str(note)]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["ok"] is True
    assert payload["editor"] == "micro"


def test_alias_and_pinned_meta_cli(
    isolated_home: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    proj = tmp_path / "codebase"
    proj.mkdir()

    assert main(["--add-pinned", str(proj)]) == 0
    capsys.readouterr()

    assert main(["--set-alias", str(proj), "--alias", "My Project"]) == 0
    alias_res = json.loads(capsys.readouterr().out)
    assert alias_res["ok"] is True
    assert alias_res["alias"] == "My Project"

    assert (
        main(
            [
                "--update-pinned-meta",
                str(proj),
                "--note",
                "conta jp",
                "--due-date",
                "2026-12-30",
            ]
        )
        == 0
    )
    meta_res = json.loads(capsys.readouterr().out)
    assert meta_res["ok"] is True
    assert meta_res["note"] == "conta jp"
    assert meta_res["due_date"] == "2026-12-30"
    assert meta_res["pinned"][0]["name"] == "My Project"
    assert meta_res["pinned"][0]["alias"] == "My Project"

    assert main(["--reorder-pinned", json.dumps([str(proj)])]) == 0
    reorder_res = json.loads(capsys.readouterr().out)
    assert reorder_res["ok"] is True
    assert reorder_res["pinned"][0]["name"] == "My Project"
    assert reorder_res["pinned"][0]["alias"] == "My Project"

    assert main([]) == 0
    default_payload = json.loads(capsys.readouterr().out)
    pinned_item = default_payload["pinned"][0]
    assert pinned_item["name"] == "My Project"
    assert pinned_item["original_name"] == "codebase"
    assert pinned_item["note"] == "conta jp"
    assert pinned_item["due_date"] == "2026-12-30"


def test_preview_cli(
    isolated_home: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    doc = tmp_path / "guide.md"
    doc.write_text("# Hello", encoding="utf-8")

    assert main(["--preview", str(doc)]) == 0
    res = json.loads(capsys.readouterr().out)
    assert res["ok"] is True
    assert res["kind"] == "markdown"
    assert res["content"] == "# Hello"


def test_set_note_cli_applies_to_any_item_and_clears(
    isolated_home: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    report = tmp_path / "report.pdf"
    report.write_text("%PDF", encoding="utf-8")

    # Works even when the item is NOT pinned.
    assert (
        main(
            [
                "--set-note",
                str(report),
                "--note",
                "entrega dia 20",
                "--due-date",
                "2027-01-20",
            ]
        )
        == 0
    )
    note_res = json.loads(capsys.readouterr().out)
    assert note_res["ok"] is True
    assert note_res["note"] == "entrega dia 20"
    assert note_res["due_date"] == "2027-01-20"

    # Also surfaces when pinned later and clears cleanly.
    assert main(["--add-pinned", str(report)]) == 0
    pin_res = json.loads(capsys.readouterr().out)
    assert pin_res["pinned"][0]["note"] == "entrega dia 20"
    assert pin_res["pinned"][0]["due_date"] == "2027-01-20"

    assert (
        main(["--set-note", str(report), "--note", "", "--due-date", ""]) == 0
    )
    clear_res = json.loads(capsys.readouterr().out)
    assert clear_res["ok"] is True
    assert clear_res["note"] == ""
    assert clear_res["due_date"] == ""

    assert main([]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["pinned"][0]["note"] == ""
    assert payload["pinned"][0]["due_date"] == ""


def test_hide_and_unhide_item_cli(
    isolated_home: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    doc = tmp_path / "draft.txt"
    doc.write_text("draft", encoding="utf-8")

    assert main(["--hide-item", str(doc)]) == 0
    hidden = json.loads(capsys.readouterr().out)
    assert hidden["ok"] is True
    assert hidden["hidden"] is True
    assert str(doc.resolve()) in hidden["hidden_items"]

    assert main(["--unhide-item", str(doc)]) == 0
    restored = json.loads(capsys.readouterr().out)
    assert restored["ok"] is True
    assert restored["hidden"] is False
    assert restored["hidden_items"] == []
