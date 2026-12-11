"""Tests for utils.drag_export temporary folder ZIP archiving."""

import os
from pathlib import Path
import time
import zipfile

from utils.drag_export import (
    EXPORT_MAX_AGE_SECONDS,
    cleanup_drag_export,
    cleanup_stale_exports,
    create_folder_zip,
    export_directory,
)


def test_create_folder_zip_excludes_hidden_generated_and_symlinks(
    isolated_home: Path, tmp_path: Path
) -> None:
    proj = tmp_path / "sample_proj"
    proj.mkdir()
    (proj / "main.py").write_text("print('hi')\n", encoding="utf-8")
    (proj / ".secret").write_text("hidden", encoding="utf-8")

    node_mod = proj / "node_modules"
    node_mod.mkdir()
    (node_mod / "pkg.js").write_text("ignored", encoding="utf-8")

    hidden_dir = proj / ".git"
    hidden_dir.mkdir()
    (hidden_dir / "HEAD").write_text("ref", encoding="utf-8")

    outside = tmp_path / "outside.txt"
    outside.write_text("nope", encoding="utf-8")
    (proj / "link.txt").symlink_to(outside)

    result = create_folder_zip(str(proj))
    assert result["ok"] is True
    archive_path = Path(result["path"])
    assert archive_path.is_file()
    assert result["url"].startswith("file://")

    with zipfile.ZipFile(archive_path, "r") as zf:
        names = set(zf.namelist())
    assert "sample_proj/main.py" in names
    assert all(".secret" not in name for name in names)
    assert all("node_modules" not in name for name in names)
    assert all(".git" not in name for name in names)
    assert all("link.txt" not in name for name in names)

    cleanup = cleanup_drag_export(result["token"])
    assert cleanup["ok"] is True
    assert not archive_path.exists()


def test_create_folder_zip_rejects_symlink_root_and_invalid_tokens(
    isolated_home: Path, tmp_path: Path
) -> None:
    real_dir = tmp_path / "real"
    real_dir.mkdir()
    link_dir = tmp_path / "link"
    link_dir.symlink_to(real_dir)

    res = create_folder_zip(str(link_dir))
    assert res["ok"] is False

    assert cleanup_drag_export("../bad")["ok"] is False
    assert cleanup_drag_export("short")["ok"] is False


def test_cleanup_stale_exports_removes_expired_only(
    isolated_home: Path, tmp_path: Path
) -> None:
    proj = tmp_path / "folder"
    proj.mkdir()
    (proj / "a.txt").write_text("ok", encoding="utf-8")

    old_res = create_folder_zip(str(proj))
    fresh_res = create_folder_zip(str(proj))
    assert old_res["ok"] and fresh_res["ok"]

    old_dir = export_directory() / old_res["token"]
    fresh_dir = export_directory() / fresh_res["token"]
    expired_mtime = time.time() - EXPORT_MAX_AGE_SECONDS - 120
    os.utime(old_dir, (expired_mtime, expired_mtime))

    cleanup_stale_exports(export_directory())
    assert not old_dir.exists()
    assert fresh_dir.exists()
