"""Tests for utils.snapshot_cache mtime-indexed disk snapshot cache."""

from pathlib import Path

from utils.snapshot_cache import (
    SNAPSHOT_MAX_AGE_SECONDS,
    compute_sources_fingerprint,
    load_cached_snapshot,
    save_cached_snapshot,
)


def test_snapshot_cache_hit_invalidation_and_ttl(tmp_path: Path) -> None:
    source_a = tmp_path / "recently-used.xbel"
    source_a.write_text("<xbel/>", encoding="utf-8")
    cache_file = tmp_path / "snapshot.json"

    fp1 = compute_sources_fingerprint(
        [source_a], {"limit": 50, "include_missing": False}
    )
    payload = {"ok": True, "recent_files": [{"name": "a.txt"}]}

    assert save_cached_snapshot(fp1, payload, now=1000.0, cache_path=cache_file)
    assert (
        load_cached_snapshot(fp1, now=1050.0, cache_path=cache_file) == payload
    )

    # Expired TTL must miss.
    expired_time = 1000.0 + SNAPSHOT_MAX_AGE_SECONDS + 1
    assert (
        load_cached_snapshot(fp1, now=expired_time, cache_path=cache_file)
        is None
    )

    # Changing params or source file content must change fingerprint and miss.
    fp_params = compute_sources_fingerprint(
        [source_a], {"limit": 20, "include_missing": False}
    )
    assert fp_params != fp1
    assert (
        load_cached_snapshot(fp_params, now=1050.0, cache_path=cache_file)
        is None
    )

    source_a.write_text("<xbel><bookmark/></xbel>", encoding="utf-8")
    fp2 = compute_sources_fingerprint(
        [source_a], {"limit": 50, "include_missing": False}
    )
    assert fp2 != fp1
    assert (
        load_cached_snapshot(fp2, now=1050.0, cache_path=cache_file) is None
    )
