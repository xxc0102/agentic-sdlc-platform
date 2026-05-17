from __future__ import annotations

from pathlib import Path


def default_build_commands(worktree_path: str | Path) -> list[list[str]]:
    path = Path(worktree_path)
    if (path / "package.json").exists():
        return [["npm", "install"], ["npm", "run", "build"]]
    if (path / "pom.xml").exists():
        return [["mvn", "test"], ["mvn", "package"]]
    if (path / "pyproject.toml").exists() or (path / "pytest.ini").exists():
        return [["pytest"]]
    return []

