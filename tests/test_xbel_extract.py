"""Tests for xbel_logic.extract_items."""

import logging
from pathlib import Path

import pytest

from logger import log as tracker_log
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


def test_xbel_sorts_by_timestamp_and_deduplicates_symlinks(
    isolated_home: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    deep = isolated_home / "Very" / "Long" / "Nested" / "Dir"
    deep.mkdir(parents=True)
    pdf_reopened = deep / "paper.pdf"
    older_txt = deep / "old.txt"
    pdf_reopened.write_text("%PDF", encoding="utf-8")
    older_txt.write_text("old", encoding="utf-8")

    short_link = isolated_home / "Dir"
    short_link.symlink_to(deep)
    symlinked_pdf = short_link / "paper.pdf"

    xbel_dir = isolated_home / ".local" / "share"
    xbel_dir.mkdir(parents=True)
    xbel_file = xbel_dir / "recently-used.xbel"
    # paper.pdf appears FIRST in XML (old position) but has NEWEST timestamp!
    xbel_file.write_text(
        f"""<?xml version="1.0" encoding="UTF-8"?>
<xbel version="1.0">
  <bookmark href="{pdf_reopened.as_uri()}"
            modified="2026-12-20T10:00:00Z"/>
  <bookmark href="{symlinked_pdf.as_uri()}"
            modified="2026-12-19T10:00:00Z"/>
  <bookmark href="{older_txt.as_uri()}"
            modified="2026-12-18T10:00:00Z"/>
</xbel>
""",
        encoding="utf-8",
    )

    monkeypatch.setattr(
        "xbel_logic.extract_items.is_path_blacklisted",
        lambda _path, _excluded=None: False,
    )

    # With limit=1, the reopened PDF must win despite being first in XML.
    top_files, _ = get_xbel_recent_items(limit=1)
    assert len(top_files) == 1
    assert top_files[0]["name"] == "paper.pdf"

    # Symlink and real path must collapse into a single deduplicated entry.
    all_files, all_dirs = get_xbel_recent_items(limit=10)
    assert len(all_files) == 2
    assert len(all_dirs) == 1
    assert all_dirs[0]["path"] == str(short_link)


def test_xbel_unavailable_paths_log_debug_only(
    isolated_home: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    missing_path = isolated_home / "Projects" / "removed_doc.pdf"
    xbel_dir = isolated_home / ".local" / "share"
    xbel_dir.mkdir(parents=True)
    xbel_file = xbel_dir / "recently-used.xbel"
    xbel_file.write_text(
        f"""<?xml version="1.0" encoding="UTF-8"?>
<xbel version="1.0">
  <bookmark href="{missing_path.as_uri()}"
            modified="2026-12-20T10:00:00Z"/>
</xbel>
""",
        encoding="utf-8",
    )

    monkeypatch.setattr(
        "xbel_logic.extract_items.is_path_blacklisted",
        lambda _path, _excluded=None: False,
    )

    records: list[logging.LogRecord] = []

    class _RecordCollector(logging.Handler):
        def emit(self, record: logging.LogRecord) -> None:
            records.append(record)

    collector = _RecordCollector(level=logging.DEBUG)
    tracker_log.addHandler(collector)
    try:
        files, dirs = get_xbel_recent_items(limit=10, include_missing=False)
    finally:
        tracker_log.removeHandler(collector)

    assert files == []
    assert dirs == []
    assert all(record.levelno < logging.WARNING for record in records)
    assert any(
        record.levelno == logging.DEBUG
        and "Skipping unavailable path" in record.getMessage()
        for record in records
    )
