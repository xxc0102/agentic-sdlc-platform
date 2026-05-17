from __future__ import annotations

from pathlib import Path

from app.runners.codex_exec import CodexExecRequest, CodexExecRunner
from app.runners.command_runner import CommandResult


class FakeCommandRunner:
    def __init__(self) -> None:
        self.command: list[str] | None = None

    def run(self, command, cwd, stdout_path, stderr_path, timeout_seconds):
        self.command = list(command)
        Path(stdout_path).write_text("", encoding="utf-8")
        Path(stderr_path).write_text("", encoding="utf-8")
        return CommandResult(
            command=list(command),
            cwd=Path(cwd),
            exit_code=0,
            stdout_path=Path(stdout_path),
            stderr_path=Path(stderr_path),
        )


def test_codex_exec_builds_expected_command(tmp_path):
    fake = FakeCommandRunner()
    runner = CodexExecRunner(command_runner=fake)  # type: ignore[arg-type]
    request = CodexExecRequest(
        cwd=tmp_path,
        prompt="Implement the plan",
        model="gpt-5.4",
        sandbox="workspace-write",
        output_last_message_path=tmp_path / "last.md",
        json_log_path=tmp_path / "codex.jsonl",
        stderr_path=tmp_path / "codex.err",
        timeout_seconds=10,
    )

    result = runner.run(request)

    assert result.exit_code == 0
    assert fake.command == [
        "codex",
        "exec",
        "-C",
        str(tmp_path),
        "--json",
        "-m",
        "gpt-5.4",
        "-s",
        "workspace-write",
        "--output-last-message",
        str(tmp_path / "last.md"),
        "Implement the plan",
    ]


def test_codex_exec_resume_builds_real_resume_command(tmp_path):
    fake = FakeCommandRunner()
    runner = CodexExecRunner(command_runner=fake)  # type: ignore[arg-type]
    thread_id = "019e1f6c-ecde-7372-8309-70cf02cc8f4a"
    request = CodexExecRequest(
        cwd=tmp_path,
        prompt="Continue the approved plan",
        model="gpt-5.4",
        sandbox="workspace-write",
        output_last_message_path=tmp_path / "last.md",
        json_log_path=tmp_path / "codex.jsonl",
        stderr_path=tmp_path / "codex.err",
        timeout_seconds=10,
        resume_thread_id=thread_id,
    )

    result = runner.run(request)

    assert result.exit_code == 0
    assert fake.command == [
        "codex",
        "exec",
        "resume",
        thread_id,
        "--json",
        "-m",
        "gpt-5.4",
        "-c",
        'sandbox_mode="workspace-write"',
        "--output-last-message",
        str(tmp_path / "last.md"),
        "Continue the approved plan",
    ]
