"""Rotating file and console logger configuration for Recents Tracker."""

import logging
import os
from logging.handlers import RotatingFileHandler
from pathlib import Path

MAX_LOG_SIZE = 2 * 1024 * 1024  # 2 MB per log file
LOG_BACKUP_COUNT = 3  # widget.log + .1, .2, .3 (~8 MB total cap)
LOG_LEVEL_ENV_VAR = "RECENTS_TRACKER_LOG_LEVEL"


def _resolve_log_file() -> Path:
    state_home = os.environ.get("XDG_STATE_HOME") or "~/.local/state"
    log_dir = Path(state_home).expanduser() / "recent-tracker"
    return log_dir / "widget.log"


def _resolve_file_log_level(default: int = logging.INFO) -> int:
    raw_level = os.environ.get(LOG_LEVEL_ENV_VAR, "").strip().upper()
    if not raw_level:
        return default
    resolved = getattr(logging, raw_level, None)
    return resolved if isinstance(resolved, int) else default


def configure_logger(
    logger_name: str = "recent_tracker",
    log_file: Path | None = None,
    max_bytes: int = MAX_LOG_SIZE,
    backup_count: int = LOG_BACKUP_COUNT,
    file_level: int | None = None,
) -> logging.Logger:
    """Configure a rotating file and console logger."""
    target_file = log_file if log_file is not None else _resolve_log_file()
    try:
        target_file.parent.mkdir(parents=True, exist_ok=True)
    except OSError:
        pass

    logger = logging.getLogger(logger_name)
    logger.setLevel(logging.DEBUG)
    logger.propagate = False

    if logger.handlers:
        return logger

    formatter = logging.Formatter(
        "[%(asctime)s] [%(levelname)s] "
        "[%(filename)s:%(lineno)d]: %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    resolved_level = (
        file_level if file_level is not None else _resolve_file_log_level()
    )

    try:
        file_handler = RotatingFileHandler(
            target_file,
            maxBytes=max_bytes,
            backupCount=backup_count,
            encoding="utf-8",
            delay=True,
        )
        file_handler.setLevel(resolved_level)
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
    except OSError:
        pass

    stream_handler = logging.StreamHandler()
    stream_handler.setLevel(logging.WARNING)
    stream_handler.setFormatter(formatter)
    logger.addHandler(stream_handler)

    return logger


def setup_logger() -> logging.Logger:
    """Configure the default Recents Tracker logger."""
    return configure_logger()


log = setup_logger()
