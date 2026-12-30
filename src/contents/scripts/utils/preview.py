#!/usr/bin/env python3

"""On-demand lightweight item preview builder (text, Markdown, image, dir)."""

import hashlib
from pathlib import Path
import re
import shutil
import subprocess
from typing import Any

from logger import log
from utils.storage import validate_safe_target_path, widget_cache_dir

MAX_TEXT_PREVIEW_BYTES = 32 * 1024
MAX_FOLDER_PREVIEW_ENTRIES = 50
MAX_PDF_CACHE_FILES = 30
PDF_RENDER_TIMEOUT_SECONDS = 5

IMAGE_EXTENSIONS = {
    ".png",
    ".jpg",
    ".jpeg",
    ".webp",
    ".gif",
    ".svg",
    ".bmp",
    ".ico",
}
MARKDOWN_EXTENSIONS = {".md", ".markdown"}

_MD_REMOTE_IMAGE_RE = re.compile(
    r"!\[([^\]]*)\]\(\s*https?://[^)\s]+(?:\s+[\"'][^\"']*[\"'])?\s*\)",
    re.IGNORECASE,
)
_HTML_IMG_TAG_RE = re.compile(r"<img\b[^>]*>", re.IGNORECASE)


def _sanitize_markdown_preview(content: str) -> str:
    """Strip remote image references so Qt MarkdownText makes no requests."""

    def _replace_md_image(match: re.Match[str]) -> str:
        alt = match.group(1).strip()
        return f"[image: {alt}]" if alt else "[image]"

    sanitized = _MD_REMOTE_IMAGE_RE.sub(_replace_md_image, content)
    return _HTML_IMG_TAG_RE.sub("[image]", sanitized)


def _pdf_cache_dir() -> Path:
    cache_dir = widget_cache_dir() / "pdf-previews"
    cache_dir.mkdir(parents=True, exist_ok=True, mode=0o700)
    try:
        cache_dir.chmod(0o700)
    except OSError:
        pass
    return cache_dir


def _prune_pdf_cache(cache_dir: Path) -> None:
    try:
        files = sorted(
            (p for p in cache_dir.iterdir() if p.is_file()),
            key=lambda p: p.stat().st_mtime,
            reverse=True,
        )
        for stale in files[MAX_PDF_CACHE_FILES:]:
            stale.unlink(missing_ok=True)
    except OSError:
        pass


def _preview_folder(path: Path) -> dict[str, Any]:
    entries: list[dict[str, Any]] = []
    try:
        for child in path.iterdir():
            if child.name.startswith("."):
                continue
            try:
                is_dir = child.is_dir()
            except OSError:
                is_dir = False
            entries.append({"name": child.name, "is_dir": is_dir})
    except OSError as exc:
        return {"ok": False, "error": f"Could not inspect folder: {exc}"}

    entries.sort(key=lambda e: (not e["is_dir"], str(e["name"]).casefold()))
    total = len(entries)
    return {
        "ok": True,
        "kind": "folder",
        "name": path.name or str(path),
        "path": str(path),
        "entries": entries[:MAX_FOLDER_PREVIEW_ENTRIES],
        "total_entries": total,
        "truncated": total > MAX_FOLDER_PREVIEW_ENTRIES,
    }


def _preview_pdf(path: Path, size_bytes: int) -> dict[str, Any]:
    pdftoppm = shutil.which("pdftoppm")
    if not pdftoppm:
        return {
            "ok": True,
            "kind": "unsupported",
            "name": path.name,
            "path": str(path),
            "size_bytes": size_bytes,
            "message": (
                "Install poppler-utils (pdftoppm) to preview PDF pages."
            ),
        }

    try:
        mtime_ns = path.stat().st_mtime_ns
    except OSError as exc:
        return {"ok": False, "error": f"Could not stat PDF: {exc}"}

    cache_dir = _pdf_cache_dir()
    digest = hashlib.sha256(
        f"{path}:{mtime_ns}:{size_bytes}".encode("utf-8")
    ).hexdigest()[:24]
    prefix = cache_dir / digest
    png_path = Path(f"{prefix}.png")

    if not png_path.is_file():
        cmd = [
            pdftoppm,
            "-png",
            "-f",
            "1",
            "-l",
            "1",
            "-singlefile",
            "-scale-to",
            "900",
            str(path),
            str(prefix),
        ]
        try:
            subprocess.run(
                cmd,
                check=True,
                capture_output=True,
                timeout=PDF_RENDER_TIMEOUT_SECONDS,
            )
            if png_path.is_file():
                png_path.chmod(0o600)
            _prune_pdf_cache(cache_dir)
        except (OSError, subprocess.SubprocessError) as exc:
            log.warning(f"PDF preview failed for '{path}': {exc}")
            return {
                "ok": True,
                "kind": "unsupported",
                "name": path.name,
                "path": str(path),
                "size_bytes": size_bytes,
                "message": "Could not render PDF preview.",
            }

    if not png_path.is_file():
        return {
            "ok": True,
            "kind": "unsupported",
            "name": path.name,
            "path": str(path),
            "size_bytes": size_bytes,
            "message": "PDF preview image was not generated.",
        }

    return {
        "ok": True,
        "kind": "pdf_image",
        "name": path.name,
        "path": str(path),
        "url": png_path.as_uri(),
        "size_bytes": size_bytes,
    }


def _preview_text_or_binary(path: Path, size_bytes: int) -> dict[str, Any]:
    try:
        with open(path, "rb") as handle:
            raw = handle.read(MAX_TEXT_PREVIEW_BYTES + 1)
    except OSError as exc:
        return {"ok": False, "error": f"Could not read file: {exc}"}

    truncated = len(raw) > MAX_TEXT_PREVIEW_BYTES
    sample = raw[:MAX_TEXT_PREVIEW_BYTES]

    if b"\x00" in sample:
        return {
            "ok": True,
            "kind": "unsupported",
            "name": path.name,
            "path": str(path),
            "size_bytes": size_bytes,
            "message": "Binary file preview is not available.",
        }

    try:
        content = sample.decode("utf-8")
    except UnicodeDecodeError:
        if truncated:
            # Trim up to 3 trailing bytes in case the 32 KB slice split UTF-8.
            decoded: str | None = None
            for trim in (1, 2, 3):
                try:
                    decoded = sample[:-trim].decode("utf-8")
                    break
                except UnicodeDecodeError:
                    continue
            if decoded is not None:
                content = decoded
            else:
                return {
                    "ok": True,
                    "kind": "unsupported",
                    "name": path.name,
                    "path": str(path),
                    "size_bytes": size_bytes,
                    "message": "Non-UTF-8 file preview is not available.",
                }
        else:
            return {
                "ok": True,
                "kind": "unsupported",
                "name": path.name,
                "path": str(path),
                "size_bytes": size_bytes,
                "message": "Non-UTF-8 file preview is not available.",
            }

    kind = (
        "markdown" if path.suffix.lower() in MARKDOWN_EXTENSIONS else "text"
    )
    if kind == "markdown":
        content = _sanitize_markdown_preview(content)
    return {
        "ok": True,
        "kind": kind,
        "name": path.name,
        "path": str(path),
        "content": content,
        "truncated": truncated,
        "size_bytes": size_bytes,
    }


def build_item_preview(raw_path: str) -> dict[str, Any]:
    """Build a lightweight preview payload for a local file or folder."""
    path, error = validate_safe_target_path(raw_path)
    if error or path is None:
        return {"ok": False, "error": error or "Invalid path."}

    if not path.exists():
        return {
            "ok": False,
            "missing": True,
            "error": f"Item no longer exists: {path}",
        }

    if path.is_dir():
        return _preview_folder(path)

    if not path.is_file():
        return {
            "ok": True,
            "kind": "unsupported",
            "name": path.name or str(path),
            "path": str(path),
            "message": "Preview is not available for this item type.",
        }

    try:
        size_bytes = path.stat().st_size
    except OSError as exc:
        return {"ok": False, "error": f"Could not inspect file: {exc}"}

    suffix = path.suffix.lower()
    if suffix in IMAGE_EXTENSIONS:
        return {
            "ok": True,
            "kind": "image",
            "name": path.name,
            "path": str(path),
            "url": path.resolve(strict=False).as_uri(),
            "size_bytes": size_bytes,
        }

    if suffix == ".pdf":
        return _preview_pdf(path, size_bytes)

    return _preview_text_or_binary(path, size_bytes)
