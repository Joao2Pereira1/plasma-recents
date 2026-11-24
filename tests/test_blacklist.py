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
