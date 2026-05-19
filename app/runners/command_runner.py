from __future__ import annotations

import os
import signal
import subprocess
import threading
import time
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
    timeout_reason: str | None = None


class CommandRunner:
    def _copy_stream(
        self,
        source: IO[str] | None,
        target: IO[str],
        activity_callback: callable | None = None,
    ) -> None:
        if source is None:
            return
        for line in source:
            target.write(line)
            target.flush()
            if activity_callback is not None:
                activity_callback()

    def run(
        self,
        command: Sequence[str],
        cwd: str | Path,
        stdout_path: str | Path,
        stderr_path: str | Path,
        timeout_seconds: int = 900,
        idle_timeout_seconds: int | None = None,
    ) -> CommandResult:
        cwd_path = Path(cwd)
        stdout_file = Path(stdout_path)
        stderr_file = Path(stderr_path)
        stdout_file.parent.mkdir(parents=True, exist_ok=True)
        stderr_file.parent.mkdir(parents=True, exist_ok=True)

        stdout_handle = stdout_file.open("w", encoding="utf-8")
        stderr_handle = stderr_file.open("w", encoding="utf-8")
        process: subprocess.Popen[str] | None = None
        lock = threading.Lock()
        last_output_at = time.monotonic()

        def mark_output() -> None:
            nonlocal last_output_at
            with lock:
                last_output_at = time.monotonic()

        def seconds_since_output() -> float:
            with lock:
                return time.monotonic() - last_output_at

        def terminate_process_tree() -> None:
            if process is None:
                return
            try:
                if os.name == "posix":
                    os.killpg(process.pid, signal.SIGKILL)
                else:
                    process.kill()
            except ProcessLookupError:
                return
            except OSError:
                process.kill()

        try:
            started_at = time.monotonic()
            popen_kwargs: dict[str, object] = {}
            if os.name == "posix":
                popen_kwargs["start_new_session"] = True
            elif os.name == "nt":
                popen_kwargs["creationflags"] = subprocess.CREATE_NEW_PROCESS_GROUP
            process = subprocess.Popen(
                list(command),
                cwd=cwd_path,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                bufsize=1,
                **popen_kwargs,
            )
            stdout_thread = threading.Thread(
                target=self._copy_stream,
                args=(process.stdout, stdout_handle, mark_output),
                daemon=True,
            )
            stderr_thread = threading.Thread(
                target=self._copy_stream,
                args=(process.stderr, stderr_handle, mark_output),
                daemon=True,
            )
            stdout_thread.start()
            stderr_thread.start()

            timed_out = False
            timeout_reason: str | None = None
            exit_code: int | None = None
            while exit_code is None:
                exit_code = process.poll()
                if exit_code is not None:
                    break

                elapsed = time.monotonic() - started_at
                if timeout_seconds > 0 and elapsed >= timeout_seconds:
                    timed_out = True
                    timeout_reason = "total"
                    stderr_handle.write("command timed out\n")
                    stderr_handle.flush()
                    terminate_process_tree()
                    exit_code = 124
                    break

                if (
                    idle_timeout_seconds is not None
                    and idle_timeout_seconds > 0
                    and seconds_since_output() >= idle_timeout_seconds
                ):
                    timed_out = True
                    timeout_reason = "idle"
                    stderr_handle.write(f"command timed out: no output for {idle_timeout_seconds}s\n")
                    stderr_handle.flush()
                    terminate_process_tree()
                    exit_code = 124
                    break

                time.sleep(0.1)

            stdout_thread.join(timeout=5)
            stderr_thread.join(timeout=5)
            return CommandResult(
                command=list(command),
                cwd=cwd_path,
                exit_code=exit_code if exit_code is not None else 124,
                stdout_path=stdout_file,
                stderr_path=stderr_file,
                timed_out=timed_out,
                timeout_reason=timeout_reason,
            )
        finally:
            if process and process.stdout:
                process.stdout.close()
            if process and process.stderr:
                process.stderr.close()
            stdout_handle.close()
            stderr_handle.close()
