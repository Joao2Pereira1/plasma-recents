"""Tests for utils.preview lightweight item preview builder."""

from pathlib import Path
from typing import Any

import pytest

from utils import preview


def test_preview_text_markdown_and_truncation(tmp_path: Path) -> None:
    md_file = tmp_path / "README.md"
    md_file.write_text("# Title\n\nBody text", encoding="utf-8")
    md_res = preview.build_item_preview(str(md_file))
    assert md_res["ok"] is True
    assert md_res["kind"] == "markdown"
    assert "# Title" in md_res["content"]
    assert md_res["truncated"] is False

    big_text = tmp_path / "big.log"
    big_text.write_text("a" * (preview.MAX_TEXT_PREVIEW_BYTES + 200), encoding="utf-8")
    big_res = preview.build_item_preview(str(big_text))
    assert big_res["ok"] is True
    assert big_res["kind"] == "text"
    assert big_res["truncated"] is True
    assert len(big_res["content"]) == preview.MAX_TEXT_PREVIEW_BYTES


def test_preview_image_folder_and_binary(tmp_path: Path) -> None:
    img = tmp_path / "photo.png"
    img.write_bytes(b"\x89PNG\r\n\x1a\n")
    img_res = preview.build_item_preview(str(img))
    assert img_res["ok"] is True
    assert img_res["kind"] == "image"
    assert img_res["url"].startswith("file://")

    binary = tmp_path / "app.bin"
    binary.write_bytes(b"\x00\x01\x02binary")
    bin_res = preview.build_item_preview(str(binary))
    assert bin_res["ok"] is True
    assert bin_res["kind"] == "unsupported"
    assert "binary" in bin_res["message"].lower()

    folder = tmp_path / "workspace"
    folder.mkdir()
    (folder / "zeta.txt").write_text("z", encoding="utf-8")
    (folder / "alpha_dir").mkdir()
    (folder / ".hidden").write_text("h", encoding="utf-8")
    dir_res = preview.build_item_preview(str(folder))
    assert dir_res["ok"] is True
    assert dir_res["kind"] == "folder"
    assert dir_res["total_entries"] == 2
    assert dir_res["entries"] == [
        {"name": "alpha_dir", "is_dir": True},
        {"name": "zeta.txt", "is_dir": False},
    ]


def test_preview_pdf_with_and_without_pdftoppm(
    isolated_home: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    pdf = tmp_path / "slides.pdf"
    pdf.write_bytes(b"%PDF-1.4\n")

    monkeypatch.setattr(preview.shutil, "which", lambda _tool: None)
    no_tool = preview.build_item_preview(str(pdf))
    assert no_tool["ok"] is True
    assert no_tool["kind"] == "unsupported"
    assert "pdftoppm" in no_tool["message"].lower()

    monkeypatch.setattr(preview.shutil, "which", lambda _tool: "/usr/bin/pdftoppm")

    def fake_run(cmd: list[str], **_kwargs: Any) -> None:
        out_prefix = Path(cmd[-1])
        Path(f"{out_prefix}.png").write_bytes(b"\x89PNG\r\n")

    monkeypatch.setattr(preview.subprocess, "run", fake_run)
    rendered = preview.build_item_preview(str(pdf))
    assert rendered["ok"] is True
    assert rendered["kind"] == "pdf_image"
    assert rendered["url"].startswith("file://")
    assert rendered["url"].endswith(".png")


def test_preview_rejects_missing_and_relative_paths(tmp_path: Path) -> None:
    missing = preview.build_item_preview(str(tmp_path / "missing.txt"))
    assert missing["ok"] is False
    assert missing.get("missing") is True

    rel = preview.build_item_preview("relative/path.txt")
    assert rel["ok"] is False
