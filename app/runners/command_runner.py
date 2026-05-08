from __future__ import annotations

import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Sequence


@dataclass(frozen=True)
class CommandResult:
    command: list[str]
    cwd: Path
    exit_code: int
    stdout_path: Path
    stderr_path: Path
    timed_out: bool = False


class CommandRunner:
    def run(
        self,
        command: Sequence[str],
        cwd: str | Path,
        stdout_path: str | Path,
        stderr_path: str | Path,
        timeout_seconds: int = 900,
    ) -> CommandResult:
        cwd_path = Path(cwd)
        stdout_file = Path(stdout_path)
        stderr_file = Path(stderr_path)
        stdout_file.parent.mkdir(parents=True, exist_ok=True)
        stderr_file.parent.mkdir(parents=True, exist_ok=True)

        try:
            completed = subprocess.run(
                list(command),
                cwd=cwd_path,
                capture_output=True,
                text=True,
                timeout=timeout_seconds,
                check=False,
            )
            stdout_file.write_text(completed.stdout, encoding="utf-8")
            stderr_file.write_text(completed.stderr, encoding="utf-8")
            return CommandResult(
                command=list(command),
                cwd=cwd_path,
                exit_code=completed.returncode,
                stdout_path=stdout_file,
                stderr_path=stderr_file,
            )
        except subprocess.TimeoutExpired as exc:
            stdout_file.write_text(exc.stdout or "", encoding="utf-8")
            stderr_file.write_text(exc.stderr or "command timed out", encoding="utf-8")
            return CommandResult(
                command=list(command),
                cwd=cwd_path,
                exit_code=124,
                stdout_path=stdout_file,
                stderr_path=stderr_file,
                timed_out=True,
            )

