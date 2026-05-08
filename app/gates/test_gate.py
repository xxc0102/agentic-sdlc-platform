from __future__ import annotations

from pathlib import Path


def default_test_commands(worktree_path: str | Path) -> list[list[str]]:
    path = Path(worktree_path)
    if (path / "package.json").exists():
        return [["npm", "test"]]
    if (path / "pom.xml").exists():
        return [["mvn", "test"]]
    if (path / "pyproject.toml").exists() or (path / "pytest.ini").exists():
        return [["pytest"]]
    return []

