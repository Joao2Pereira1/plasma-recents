#!/usr/bin/env python3

"""Lightweight Git repository and branch detector reading .git/HEAD only."""

from pathlib import Path
from typing import Any


def _resolve_git_dir(folder: Path) -> Path | None:
    dot_git = folder / ".git"
    if dot_git.is_dir():
        return dot_git
    if not dot_git.is_file():
        return None

    try:
        first_line = (
            dot_git.read_text(encoding="utf-8", errors="replace")
            .splitlines()[0]
            .strip()
        )
    except (OSError, IndexError):
        return None

    prefix = "gitdir:"
    if not first_line.lower().startswith(prefix):
        return None

    raw_target = first_line[len(prefix) :].strip()
    if not raw_target:
        return None

    candidate = Path(raw_target)
    if not candidate.is_absolute():
        candidate = (folder / candidate).resolve(strict=False)
    return candidate if candidate.is_dir() else None


def detect_git_branch(folder_path: str) -> tuple[bool, str]:
    """Return (is_git_repo, branch_or_short_sha) without executing git."""
    if not folder_path:
        return False, ""

    folder = Path(folder_path).expanduser()
    if not folder.is_dir():
        return False, ""

    git_dir = _resolve_git_dir(folder)
    if git_dir is None:
        return False, ""

    head_file = git_dir / "HEAD"
    if not head_file.is_file():
        return True, ""

    try:
        head_text = head_file.read_text(
            encoding="utf-8", errors="replace"
        ).strip()
    except OSError:
        return True, ""

    if head_text.startswith("ref:"):
        ref = head_text[4:].strip()
        heads_prefix = "refs/heads/"
        if ref.startswith(heads_prefix):
            return True, ref[len(heads_prefix) :]
        return True, ref.rsplit("/", 1)[-1]

    if len(head_text) >= 7:
        return True, head_text[:7]
    return True, head_text


def enrich_items_with_git(
    items: list[dict[str, Any]],
    cache: dict[str, tuple[bool, str]] | None = None,
) -> list[dict[str, Any]]:
    """Attach is_git and git_branch metadata to existing folder items."""
    enriched: list[dict[str, Any]] = []
    shared_cache: dict[str, tuple[bool, str]] = (
        cache if cache is not None else {}
    )

    for item in items:
        copy_item = dict(item)
        kind = str(copy_item.get("kind", "")).lower()
        path = str(copy_item.get("path", ""))
        exists = copy_item.get("exists", True) is not False

        if kind in {"folder", "project"} and path and exists:
            if path not in shared_cache:
                shared_cache[path] = detect_git_branch(path)
            is_git, branch = shared_cache[path]
            copy_item["is_git"] = is_git
            copy_item["git_branch"] = branch
        else:
            copy_item.setdefault("is_git", False)
            copy_item.setdefault("git_branch", "")
        enriched.append(copy_item)
    return enriched
