"""Tests for KDE kactivitymanagerd recent resource reader."""

from pathlib import Path
import sqlite3

import pytest

from xbel_logic.kactivities import get_kactivity_recent_items


def _create_kactivities_db(
    db_path: Path, rows: list[tuple[str, float]]
) -> None:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(db_path) as conn:
        conn.execute(
            """
            CREATE TABLE ResourceScoreCache (
                usedActivity TEXT,
                initiatingAgent TEXT,
                targettedResource TEXT,
                cachedScore REAL,
                firstUpdate INTEGER,
                lastUpdate INTEGER
            )
            """
        )
        for resource, ts in rows:
            conn.execute(
                """
                INSERT INTO ResourceScoreCache
                    (usedActivity, initiatingAgent, targettedResource,
                     cachedScore, firstUpdate, lastUpdate)
                VALUES ('global', 'okular', ?, 1.0, ?, ?)
                """,
                (resource, int(ts), int(ts)),
            )


def test_kactivities_returns_empty_when_db_missing(
    isolated_home: Path,
) -> None:
    files, dirs = get_kactivity_recent_items(limit=10)
    assert files == []
    assert dirs == []


def test_kactivities_extracts_pdfs_and_respects_excluded_extensions(
    isolated_home: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    docs = isolated_home / "Documents"
    docs.mkdir()
    pdf = docs / "report.pdf"
    img = docs / "screen.png"
    pdf.write_text("%PDF-1.4", encoding="utf-8")
    img.write_bytes(b"PNG")

    db_path = (
        isolated_home
        / ".local"
        / "share"
        / "kactivitymanagerd"
        / "resources"
        / "database"
    )
    _create_kactivities_db(
        db_path,
        [
            (str(pdf), 2000),
            (img.as_uri(), 3000),
            ("https://example.com/remote.pdf", 4000),
        ],
    )

    monkeypatch.setattr(
        "xbel_logic.kactivities.is_path_blacklisted",
        lambda _path, _excluded=None: False,
    )

    files, dirs = get_kactivity_recent_items(
        limit=10, excluded_extensions=[".png"]
    )
    assert [item["path"] for item in files] == [str(pdf)]
    assert files[0]["timestamp"] == 2000
    assert any(item["path"] == str(docs) for item in dirs)
