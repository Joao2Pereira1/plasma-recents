"""Tests for rotating logger configuration and bounds."""

import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path

import pytest

from logger import (
    LOG_BACKUP_COUNT,
    LOG_LEVEL_ENV_VAR,
    MAX_LOG_SIZE,
    configure_logger,
    log,
)


def _close_and_clear_handlers(target_logger: logging.Logger) -> None:
    for handler in list(target_logger.handlers):
        handler.close()
        target_logger.removeHandler(handler)


def test_default_logger_uses_bounded_rotation_and_no_propagation() -> None:
    assert MAX_LOG_SIZE == 2 * 1024 * 1024
    assert LOG_BACKUP_COUNT == 3
    assert log.propagate is False

    rotating_handlers = [
        handler
        for handler in log.handlers
        if isinstance(handler, RotatingFileHandler)
    ]
    assert len(rotating_handlers) == 1
    assert rotating_handlers[0].maxBytes == MAX_LOG_SIZE
    assert rotating_handlers[0].backupCount == LOG_BACKUP_COUNT


def test_rotating_logger_enforces_size_and_backup_limit(
    tmp_path: Path,
) -> None:
    log_file = tmp_path / "widget.log"
    test_logger = configure_logger(
        logger_name="recent_tracker_rotation_test",
        log_file=log_file,
        max_bytes=512,
        backup_count=3,
        file_level=logging.INFO,
    )
    try:
        for index in range(120):
            test_logger.info(
                "Sample log entry number %04d %s", index, "x" * 40
            )

        assert log_file.exists()
        assert (tmp_path / "widget.log.1").exists()
        assert (tmp_path / "widget.log.2").exists()
        assert (tmp_path / "widget.log.3").exists()
        assert not (tmp_path / "widget.log.4").exists()

        total_bytes = sum(
            path.stat().st_size for path in tmp_path.glob("widget.log*")
        )
        assert total_bytes <= 512 * 5
    finally:
        _close_and_clear_handlers(test_logger)


def test_logger_respects_env_log_level_and_suppresses_debug_by_default(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv(LOG_LEVEL_ENV_VAR, raising=False)
    default_file = tmp_path / "default.log"
    default_logger = configure_logger(
        logger_name="recent_tracker_default_level_test",
        log_file=default_file,
    )
    try:
        default_logger.debug("hidden debug message")
        assert not default_file.exists()
        default_logger.info("visible info message")
        assert "visible info message" in default_file.read_text(
            encoding="utf-8"
        )
        assert "hidden debug message" not in default_file.read_text(
            encoding="utf-8"
        )
    finally:
        _close_and_clear_handlers(default_logger)

    monkeypatch.setenv(LOG_LEVEL_ENV_VAR, "DEBUG")
    debug_file = tmp_path / "debug.log"
    debug_logger = configure_logger(
        logger_name="recent_tracker_debug_level_test",
        log_file=debug_file,
    )
    try:
        debug_logger.debug("captured debug message")
        assert "captured debug message" in debug_file.read_text(
            encoding="utf-8"
        )
    finally:
        _close_and_clear_handlers(debug_logger)
