from __future__ import annotations

import sys
import threading
import time

from app.runners.command_runner import CommandRunner


def test_command_runner_streams_stdout_before_process_exits(tmp_path):
    stdout_path = tmp_path / "stdout.log"
    stderr_path = tmp_path / "stderr.log"
    runner = CommandRunner()
    result_holder = {}

    def run_command() -> None:
        result_holder["result"] = runner.run(
            command=[
                sys.executable,
                "-c",
                "import time; print('first', flush=True); time.sleep(3); print('second', flush=True)",
            ],
            cwd=tmp_path,
            stdout_path=stdout_path,
            stderr_path=stderr_path,
            timeout_seconds=8,
        )

    thread = threading.Thread(target=run_command)
    thread.start()

    deadline = time.monotonic() + 2.5
    saw_first_line_while_running = False
    while time.monotonic() < deadline:
        if stdout_path.exists() and "first" in stdout_path.read_text(encoding="utf-8"):
            saw_first_line_while_running = thread.is_alive()
            break
        time.sleep(0.05)

    thread.join(timeout=5)

    assert saw_first_line_while_running
    assert not thread.is_alive()
    assert result_holder["result"].exit_code == 0
    assert stdout_path.read_text(encoding="utf-8").splitlines() == ["first", "second"]
