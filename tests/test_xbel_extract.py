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
        lambda _path, _excluded=None: False,
    )

    recent_files, recent_dirs = get_xbel_recent_items(limit=10)
    assert len(recent_files) == 1
    assert recent_files[0]["path"] == str(note_file)
    assert recent_files[0]["exists"] is True
    assert recent_files[0]["timestamp"] > 0
    assert len(recent_dirs) == 1
    assert recent_dirs[0]["path"] == str(docs_dir)


def test_get_xbel_recent_items_supports_include_missing(
    isolated_home: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    missing_file = isolated_home / "Projects" / "gone.py"
    missing_dir = isolated_home / "Projects" / "old_dir"

    xbel_dir = isolated_home / ".local" / "share"
    xbel_dir.mkdir(parents=True)
    xbel_file = xbel_dir / "recently-used.xbel"
    xbel_file.write_text(
        f"""<?xml version="1.0" encoding="UTF-8"?>
<xbel version="1.0"
      xmlns:mime="http://www.freedesktop.org/standards/shared-mime-info">
  <bookmark href="{missing_file.as_uri()}"
            modified="2026-11-24T12:00:00Z"/>
  <bookmark href="{missing_dir.as_uri()}"
            modified="2026-11-24T12:05:00Z">
    <info><metadata><mime:mime-type type="inode/directory"/></metadata></info>
  </bookmark>
</xbel>
""",
        encoding="utf-8",
    )

    monkeypatch.setattr(
        "xbel_logic.extract_items.is_path_blacklisted",
        lambda _path, _excluded=None: False,
    )

    files_hidden, dirs_hidden = get_xbel_recent_items(
        limit=10, include_missing=False
    )
    assert files_hidden == []
    assert dirs_hidden == []

    files_shown, dirs_shown = get_xbel_recent_items(
        limit=10, include_missing=True
    )
    assert len(files_shown) == 1
    assert files_shown[0]["exists"] is False
    assert len(dirs_shown) == 1
    assert dirs_shown[0]["exists"] is False
