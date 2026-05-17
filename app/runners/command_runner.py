from __future__ import annotations

import subprocess
import threading
from dataclasses import dataclass
from pathlib import Path
from typing import IO, Sequence


@dataclass(frozen=True)
class CommandResult:
    command: list[str]
    cwd: Path
    exit_code: int
    stdout_path: Path
    stderr_path: Path
    timed_out: bool = False


class CommandRunner:
    def _copy_stream(self, source: IO[str] | None, target: IO[str]) -> None:
        if source is None:
            return
        for line in source:
            target.write(line)
            target.flush()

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

        stdout_handle = stdout_file.open("w", encoding="utf-8")
        stderr_handle = stderr_file.open("w", encoding="utf-8")
        process: subprocess.Popen[str] | None = None
        try:
            process = subprocess.Popen(
                list(command),
                cwd=cwd_path,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                bufsize=1,
            )
            stdout_thread = threading.Thread(
                target=self._copy_stream,
                args=(process.stdout, stdout_handle),
                daemon=True,
            )
            stderr_thread = threading.Thread(
                target=self._copy_stream,
                args=(process.stderr, stderr_handle),
                daemon=True,
            )
            stdout_thread.start()
            stderr_thread.start()
            try:
                exit_code = process.wait(timeout=timeout_seconds)
                timed_out = False
            except subprocess.TimeoutExpired:
                process.kill()
                exit_code = 124
                timed_out = True
                stderr_handle.write("command timed out\n")
                stderr_handle.flush()
            stdout_thread.join(timeout=5)
            stderr_thread.join(timeout=5)
            return CommandResult(
                command=list(command),
                cwd=cwd_path,
                exit_code=exit_code,
                stdout_path=stdout_file,
                stderr_path=stderr_file,
                timed_out=timed_out,
            )
        finally:
            if process and process.stdout:
                process.stdout.close()
            if process and process.stderr:
                process.stderr.close()
            stdout_handle.close()
            stderr_handle.close()
