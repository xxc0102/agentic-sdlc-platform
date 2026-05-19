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


def test_command_runner_times_out_when_process_has_no_output(tmp_path):
    stdout_path = tmp_path / "stdout.log"
    stderr_path = tmp_path / "stderr.log"
    runner = CommandRunner()

    result = runner.run(
        command=[
            sys.executable,
            "-c",
            "import time; print('first', flush=True); time.sleep(10)",
        ],
        cwd=tmp_path,
        stdout_path=stdout_path,
        stderr_path=stderr_path,
        timeout_seconds=30,
        idle_timeout_seconds=1,
    )

    assert result.exit_code == 124
    assert result.timed_out
    assert result.timeout_reason == "idle"
    assert stdout_path.read_text(encoding="utf-8").splitlines() == ["first"]
    assert "no output for 1s" in stderr_path.read_text(encoding="utf-8")


def test_command_runner_timeout_terminates_child_processes(tmp_path):
    stdout_path = tmp_path / "stdout.log"
    stderr_path = tmp_path / "stderr.log"
    marker_path = tmp_path / "child-survived.txt"
    runner = CommandRunner()

    child_code = (
        "import pathlib, time; "
        "time.sleep(2); "
        f"pathlib.Path({str(marker_path)!r}).write_text('child survived', encoding='utf-8')"
    )
    parent_code = (
        "import subprocess, sys, time; "
        f"subprocess.Popen([sys.executable, '-c', {child_code!r}]); "
        "print('child spawned', flush=True); "
        "time.sleep(30)"
    )

    result = runner.run(
        command=[sys.executable, "-c", parent_code],
        cwd=tmp_path,
        stdout_path=stdout_path,
        stderr_path=stderr_path,
        timeout_seconds=30,
        idle_timeout_seconds=1,
    )

    time.sleep(2.5)

    assert result.exit_code == 124
    assert result.timeout_reason == "idle"
    assert not marker_path.exists()
