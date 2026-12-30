"""Tests for config_loader module."""

import json
from pathlib import Path

from config_loader import (
    DEFAULT_CONFIG,
    config_path,
    ensure_config,
    load_config,
    save_config,
    validate_config,
)


def test_load_config_returns_defaults_when_missing(
    isolated_home: Path,
) -> None:
    loaded = load_config()
    assert loaded == DEFAULT_CONFIG


def test_load_config_preserves_invalid_json_and_uses_defaults(
    isolated_home: Path,
) -> None:
    path = config_path()
    path.write_text("{bad json", encoding="utf-8")

    loaded = load_config()
    assert loaded == DEFAULT_CONFIG
    assert path.read_text(encoding="utf-8") == "{bad json"


def test_validate_config_rejects_invalid_types() -> None:
    validated = validate_config(
        {
            "max_items": True,  # bool must not pass as int
            "page_size": -5,
            "show_missing_files": "yes",
            "excluded_directories": ["~/Downloads", 123, "  "],
            "vscode_db_path": "  /tmp/state.vscdb  ",
        }
    )
    assert validated["max_items"] == DEFAULT_CONFIG["max_items"]
    assert validated["page_size"] == DEFAULT_CONFIG["page_size"]
    assert validated["show_missing_files"] is False
    assert validated["excluded_directories"] == ["~/Downloads"]
    assert validated["vscode_db_path"] == "/tmp/state.vscdb"


def test_validate_config_normalizes_excluded_extensions() -> None:
    validated = validate_config(
        {
            "excluded_extensions": ["PNG", "*.tmp", " .Log ", 42, ""],
            "terminal_editor": "  /usr/bin/micro  ",
            "preview_shortcut": "  Ctrl+Space  ",
        }
    )
    assert validated["excluded_extensions"] == [".png", ".tmp", ".log"]
    assert validated["terminal_editor"] == "/usr/bin/micro"
    assert validated["preview_shortcut"] == "Ctrl+Space"


def test_validate_config_colored_badges_default_and_bool() -> None:
    assert DEFAULT_CONFIG["colored_badges"] is False
    assert validate_config({})["colored_badges"] is False
    assert validate_config({"colored_badges": True})["colored_badges"] is True
    assert (
        validate_config({"colored_badges": "yes"})["colored_badges"] is False
    )


def test_save_and_ensure_config_persist_values(isolated_home: Path) -> None:
    ensure_path = ensure_config()
    assert ensure_path.is_file()

    saved = save_config(
        {
            "max_items": 25,
            "show_vscode_tab": False,
            "colored_badges": True,
        }
    )
    assert saved["max_items"] == 25
    assert saved["show_vscode_tab"] is False
    assert saved["colored_badges"] is True

    raw = json.loads(ensure_path.read_text(encoding="utf-8"))
    assert raw["max_items"] == 25
    assert raw["colored_badges"] is True
    assert load_config()["show_vscode_tab"] is False
    assert load_config()["colored_badges"] is True


def test_validate_config_clamps_excessive_limits() -> None:
    validated = validate_config({"max_items": 999999, "page_size": 5000})
    assert validated["max_items"] == 500
    assert validated["page_size"] == 200
