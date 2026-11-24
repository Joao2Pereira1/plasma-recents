"""Rotating file and console logger configuration for Recents Tracker."""

import logging
import os
from logging.handlers import RotatingFileHandler
from pathlib import Path

MAX_LOG_SIZE = 1 * 1024 * 1024  # 1 MB


def _resolve_log_file() -> Path:
    state_home = os.environ.get("XDG_STATE_HOME") or "~/.local/state"
    log_dir = Path(state_home).expanduser() / "recent-tracker"
    return log_dir / "widget.log"


def setup_logger() -> logging.Logger:
    """Configure a structured logger writing to file and console."""
    log_file = _resolve_log_file()
    try:
        log_file.parent.mkdir(parents=True, exist_ok=True)
    except OSError:
        pass

    logger = logging.getLogger("recent_tracker")
    logger.setLevel(logging.DEBUG)

    if logger.handlers:
        return logger

    formatter = logging.Formatter(
        "[%(asctime)s] [%(levelname)s] "
        "[%(filename)s:%(lineno)d]: %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    try:
        file_handler = RotatingFileHandler(
            log_file,
            maxBytes=MAX_LOG_SIZE,
            backupCount=0,
            encoding="utf-8",
        )
        file_handler.setLevel(logging.INFO)
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
    except OSError:
        pass

    stream_handler = logging.StreamHandler()
    stream_handler.setLevel(logging.WARNING)
    stream_handler.setFormatter(formatter)
    logger.addHandler(stream_handler)

    return logger


log = setup_logger()
