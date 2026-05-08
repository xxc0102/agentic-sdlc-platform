from __future__ import annotations

from app.runners.git_worktree import GitWorktreeManager, slugify


def test_slugify_keeps_branch_safe():
    assert slugify("Coffee Shop Order API!") == "coffee-shop-order-api"


def test_worktree_path_stays_under_root(tmp_path):
    manager = GitWorktreeManager(worktrees_root=tmp_path)
    path = manager.worktree_path("019bb2a7-0000-0000-0000-000000000000", "../escape")

    assert path.is_relative_to(tmp_path.resolve())
    assert path.name == "019bb2a7-escape"

