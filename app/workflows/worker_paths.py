from __future__ import annotations

from pathlib import Path


def safe_worker_dir_name(sequence: int, role: str) -> str:
    safe_role = "".join(char if char.isalnum() or char in {"_", "-"} else "-" for char in role)
    return f"{sequence:02d}-{safe_role or 'worker'}"


def worker_artifact_dir(artifacts_root: Path, run_id: str, sequence: int, role: str) -> Path:
    return artifacts_root / run_id / "codex" / "workers" / safe_worker_dir_name(sequence, role)
