"""Tests for vscode_logic.database_locator discovery cache."""

import json
import time
from pathlib import Path

import pytest

from vscode_logic.database_locator import (
    CACHE_TTL_SECONDS,
    cache_file_path,
    discovered_state_dbs,
)


def test_discovered_state_dbs_uses_valid_cache_without_scanning(
    isolated_home: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    db_file = isolated_home / ".config" / "Code" / "state.vscdb"
    db_file.parent.mkdir(parents=True)
    db_file.write_text("", encoding="utf-8")

    cache_file_path().write_text(
        json.dumps(
            {
                "timestamp": int(time.time()),
                "databases": [{"label": "discovered", "path": str(db_file)}],
            }
        ),
        encoding="utf-8",
    )

    def fail_scan() -> list[tuple[str, Path]]:
        raise AssertionError("Filesystem scan should not run when cache is fresh")

    monkeypatch.setattr(
        "vscode_logic.database_locator._scan_filesystem_dbs", fail_scan
    )

    results = discovered_state_dbs(force_refresh=False)
    assert results == [("discovered", db_file)]


def test_discovered_state_dbs_rescans_when_expired_or_forced(
    isolated_home: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    db_file = isolated_home / ".config" / "Codium" / "state.vscdb"
    db_file.parent.mkdir(parents=True)
    db_file.write_text("", encoding="utf-8")

    cache_file_path().write_text(
        json.dumps(
            {
                "timestamp": int(time.time()) - CACHE_TTL_SECONDS - 60,
                "databases": [],
            }
        ),
        encoding="utf-8",
    )

    scan_calls = 0

    def fake_scan() -> list[tuple[str, Path]]:
        nonlocal scan_calls
        scan_calls += 1
        return [("discovered", db_file)]

    monkeypatch.setattr(
        "vscode_logic.database_locator._scan_filesystem_dbs", fake_scan
    )

    assert discovered_state_dbs(force_refresh=False) == [
        ("discovered", db_file)
    ]
    assert scan_calls == 1

    # Freshly written cache should now be reused unless force_refresh=True.
    assert discovered_state_dbs(force_refresh=False) == [
        ("discovered", db_file)
    ]
    assert scan_calls == 1

    assert discovered_state_dbs(force_refresh=True) == [
        ("discovered", db_file)
    ]
    assert scan_calls == 2
