"""Tests for xbel_logic.extract_items."""

from pathlib import Path

import pytest

from xbel_logic.extract_items import get_xbel_recent_items


def test_get_xbel_recent_items_extracts_files_and_dirs(
    isolated_home: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Ensure HOME is resolved dynamically even if imported before fixture.
    docs_dir = isolated_home / "Documents"
    docs_dir.mkdir()
    note_file = docs_dir / "note.md"
    note_file.write_text("hello", encoding="utf-8")

    xbel_dir = isolated_home / ".local" / "share"
    xbel_dir.mkdir(parents=True)
    xbel_file = xbel_dir / "recently-used.xbel"
    xbel_file.write_text(
        f"""<?xml version="1.0" encoding="UTF-8"?>
<xbel version="1.0">
  <bookmark href="{note_file.as_uri()}"
            added="2026-11-24T10:00:00Z"
            modified="2026-11-24T12:00:00Z"
            visited="2026-11-24T12:00:00Z"/>
</xbel>
""",
        encoding="utf-8",
    )

    monkeypatch.setattr(
        "os.path.expanduser",
        lambda p: p.replace("~", str(isolated_home), 1),
    )
    monkeypatch.setattr(
        "xbel_logic.extract_items.is_path_blacklisted",
        lambda _path: False,
    )

    recent_files, recent_dirs = get_xbel_recent_items(limit=10)
    assert len(recent_files) == 1
    assert recent_files[0]["path"] == str(note_file)
    assert len(recent_dirs) == 1
    assert recent_dirs[0]["path"] == str(docs_dir)
