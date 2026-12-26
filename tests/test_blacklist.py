"""Tests for utils.blacklist path filtering."""

import os

from utils.blacklist import is_path_blacklisted


def test_empty_path_is_blacklisted() -> None:
    assert is_path_blacklisted("") is True


def test_system_roots_are_blacklisted() -> None:
    assert is_path_blacklisted("/") is True
    assert is_path_blacklisted("/home") is True
    assert is_path_blacklisted("/tmp/example") is True
    assert is_path_blacklisted(os.path.expanduser("~")) is True


def test_regular_user_project_is_allowed() -> None:
    project = os.path.expanduser("~/Projects/recents-tracker")
    assert is_path_blacklisted(project) is False


def test_excluded_directories_match_exact_and_subpaths() -> None:
    excluded = ["~/Downloads", "/mnt/archive/old"]
    assert is_path_blacklisted("~/Downloads", excluded) is True
    assert (
        is_path_blacklisted("~/Downloads/file.zip", excluded) is True
    )
    assert is_path_blacklisted("~/Documents/notes.md", excluded) is False


def test_excluded_extensions_filters_matching_files_only(tmp_path) -> None:
    from utils.blacklist import (
        is_extension_excluded,
        normalize_excluded_extensions,
    )

    assert normalize_excluded_extensions(["PNG", "*.tmp", ".log", "png"]) == [
        ".png",
        ".tmp",
        ".log",
    ]
    assert is_extension_excluded("/home/user/pic.PNG", ["png"]) is True
    assert is_extension_excluded("/home/user/doc.pdf", ["png"]) is False

    # Directories with dots in their name must not be excluded by extension.
    dotted_dir = tmp_path / "release.tmp"
    dotted_dir.mkdir()
    assert is_extension_excluded(str(dotted_dir), [".tmp"]) is False


def test_blacklist_filter_precomputed_rules() -> None:
    from utils.blacklist import BlacklistFilter

    rule_filter = BlacklistFilter.from_config(
        excluded_directories=["/opt/cache"],
        excluded_extensions=["PNG", "*.bak"],
        home_dir="/home/tester",
    )
    assert rule_filter.is_path_blacklisted("/home/tester") is True
    assert rule_filter.is_path_blacklisted("/opt/cache/sub/a.txt") is True
    assert (
        rule_filter.is_path_blacklisted(
            "/home/tester/photo.PNG", is_known_file=True
        )
        is True
    )
    assert (
        rule_filter.is_path_blacklisted(
            "/home/tester/notes.md", is_known_file=True
        )
        is False
    )
