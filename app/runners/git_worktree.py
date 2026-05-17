from __future__ import annotations

import os
import re
from dataclasses import dataclass
from pathlib import Path

from app.core.config import get_settings
from app.runners.command_runner import CommandRunner


def slugify(value: str, max_length: int = 48) -> str:
    slug = re.sub(r"[^a-zA-Z0-9]+", "-", value.lower()).strip("-")
    return (slug or "task")[:max_length].strip("-") or "task"


@dataclass(frozen=True)
class WorktreeResult:
    branch_name: str
    worktree_path: Path


class GitWorktreeManager:
    def __init__(self, command_runner: CommandRunner | None = None, worktrees_root: Path | None = None):
        settings = get_settings()
        self.worktrees_root = (worktrees_root or settings.worktrees_root).resolve()
        self.command_runner = command_runner or CommandRunner()

    def branch_name(self, run_id: str, slug: str) -> str:
        run_id_short = run_id.replace("-", "")[:8]
        return f"agentic/{run_id_short}/{slugify(slug)}"

    def worktree_path(self, run_id: str, slug: str) -> Path:
        run_id_short = run_id.replace("-", "")[:8]
        path = (self.worktrees_root / f"{run_id_short}-{slugify(slug)}").resolve()
        if os.path.commonpath([self.worktrees_root, path]) != str(self.worktrees_root):
            raise ValueError("worktree path escaped WORKTREES_ROOT")
        return path

    def create_worktree(
        self,
        project_path: str | Path,
        run_id: str,
        slug: str,
        base_ref: str = "HEAD",
    ) -> WorktreeResult:
        project = Path(project_path).resolve()
        branch = self.branch_name(run_id, slug)
        path = self.worktree_path(run_id, slug)
        if path.exists():
            return WorktreeResult(branch_name=branch, worktree_path=path)
        path.parent.mkdir(parents=True, exist_ok=True)
        self.command_runner.run(
            ["git", "-C", str(project), "worktree", "add", "-b", branch, str(path), base_ref],
            cwd=project,
            stdout_path=path.parent / f"{path.name}.worktree.stdout.log",
            stderr_path=path.parent / f"{path.name}.worktree.stderr.log",
            timeout_seconds=300,
        )
        if not path.exists():
            raise RuntimeError(f"failed to create worktree at {path}")
        return WorktreeResult(branch_name=branch, worktree_path=path)

    def changed_files(self, worktree_path: str | Path) -> list[str]:
        worktree = Path(worktree_path)
        result = self.command_runner.run(
            ["git", "-C", str(worktree), "diff", "--name-only"],
            cwd=worktree,
            stdout_path=worktree / ".agentic-diff.stdout.log",
            stderr_path=worktree / ".agentic-diff.stderr.log",
            timeout_seconds=120,
        )
        if result.exit_code != 0:
            return []
        return [
            line.strip()
            for line in result.stdout_path.read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]

