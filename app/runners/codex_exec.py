from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from app.runners.command_runner import CommandResult, CommandRunner


@dataclass(frozen=True)
class CodexExecRequest:
    cwd: Path
    prompt: str
    model: str
    sandbox: str
    output_last_message_path: Path
    json_log_path: Path
    stderr_path: Path
    timeout_seconds: int = 4 * 60 * 60
    idle_timeout_seconds: int | None = None
    resume_thread_id: str | None = None


@dataclass(frozen=True)
class CodexExecResult:
    command_result: CommandResult
    output_last_message_path: Path
    json_log_path: Path

    @property
    def exit_code(self) -> int:
        return self.command_result.exit_code


class CodexExecRunner:
    def __init__(self, command_runner: CommandRunner | None = None) -> None:
        self._command_runner = command_runner or CommandRunner()

    def build_command(self, request: CodexExecRequest) -> list[str]:
        if request.resume_thread_id:
            return [
                "codex",
                "exec",
                "resume",
                request.resume_thread_id,
                "--json",
                "-m",
                request.model,
                "-c",
                f'sandbox_mode="{request.sandbox}"',
                "--output-last-message",
                str(request.output_last_message_path),
                request.prompt,
            ]
        return [
            "codex",
            "exec",
            "-C",
            str(request.cwd),
            "--json",
            "-m",
            request.model,
            "-s",
            request.sandbox,
            "--output-last-message",
            str(request.output_last_message_path),
            request.prompt,
        ]

    def run(self, request: CodexExecRequest) -> CodexExecResult:
        command = self.build_command(request)
        result = self._command_runner.run(
            command=command,
            cwd=request.cwd,
            stdout_path=request.json_log_path,
            stderr_path=request.stderr_path,
            timeout_seconds=request.timeout_seconds,
            idle_timeout_seconds=request.idle_timeout_seconds,
        )
        return CodexExecResult(
            command_result=result,
            output_last_message_path=request.output_last_message_path,
            json_log_path=request.json_log_path,
        )
