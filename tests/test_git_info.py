"""Tests for utils.git_info lightweight .git/HEAD repository detection."""

from pathlib import Path

from utils.git_info import detect_git_branch, enrich_items_with_git


def test_detect_git_branch_regular_repo_and_detached_head(
    tmp_path: Path,
) -> None:
    repo = tmp_path / "my-repo"
    git_dir = repo / ".git"
    git_dir.mkdir(parents=True)
    (git_dir / "HEAD").write_text(
        "ref: refs/heads/feature/ui\n", encoding="utf-8"
    )

    assert detect_git_branch(str(repo)) == (True, "feature/ui")

    (git_dir / "HEAD").write_text(
        "a1b2c3d4e5f67890abcdef1234567890abcdef12\n", encoding="utf-8"
    )
    assert detect_git_branch(str(repo)) == (True, "a1b2c3d")


def test_detect_git_branch_worktree_gitdir_file(tmp_path: Path) -> None:
    real_git = tmp_path / "main-repo" / ".git" / "worktrees" / "wt1"
    real_git.mkdir(parents=True)
    (real_git / "HEAD").write_text("ref: refs/heads/main\n", encoding="utf-8")

    worktree = tmp_path / "wt1"
    worktree.mkdir()
    (worktree / ".git").write_text(
        f"gitdir: {real_git}\n", encoding="utf-8"
    )

    assert detect_git_branch(str(worktree)) == (True, "main")


def test_detect_git_branch_non_repo_and_enrich_items(tmp_path: Path) -> None:
    plain = tmp_path / "plain"
    plain.mkdir()
    assert detect_git_branch(str(plain)) == (False, "")
    assert detect_git_branch(str(tmp_path / "missing")) == (False, "")

    repo = tmp_path / "repo"
    (repo / ".git").mkdir(parents=True)
    (repo / ".git" / "HEAD").write_text(
        "ref: refs/heads/dev\n", encoding="utf-8"
    )

    note = plain / "note.txt"
    note.write_text("x", encoding="utf-8")

    enriched = enrich_items_with_git(
        [
            {
                "name": "repo",
                "path": str(repo),
                "kind": "folder",
                "exists": True,
            },
            {
                "name": "plain",
                "path": str(plain),
                "kind": "folder",
                "exists": True,
            },
            {
                "name": "note.txt",
                "path": str(note),
                "kind": "file",
                "exists": True,
            },
        ]
    )
    assert enriched[0]["is_git"] is True
    assert enriched[0]["git_branch"] == "dev"
    assert enriched[1]["is_git"] is False
    assert enriched[1]["git_branch"] == ""
    assert enriched[2]["is_git"] is False


def test_enrich_items_with_git_reuses_shared_cache(
    tmp_path: Path, monkeypatch
) -> None:
    repo = tmp_path / "shared-repo"
    (repo / ".git").mkdir(parents=True)
    (repo / ".git" / "HEAD").write_text(
        "ref: refs/heads/main\n", encoding="utf-8"
    )

    calls: list[str] = []
    real_detect = detect_git_branch

    def counting_detect(folder_path: str) -> tuple[bool, str]:
        calls.append(folder_path)
        return real_detect(folder_path)

    monkeypatch.setattr("utils.git_info.detect_git_branch", counting_detect)

    shared_cache: dict[str, tuple[bool, str]] = {}
    sample = [
        {"name": "shared-repo", "path": str(repo), "kind": "folder"}
    ]
    first = enrich_items_with_git(sample, cache=shared_cache)
    second = enrich_items_with_git(sample, cache=shared_cache)
    assert first[0]["git_branch"] == "main"
    assert second[0]["git_branch"] == "main"
    assert len(calls) == 1
