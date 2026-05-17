from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class CodexMcpRequest:
    cwd: Path
    prompt: str
    model: str
    sandbox: str
    output_path: Path
    timeout_seconds: int = 3600
    thread_id: str | None = None


@dataclass(frozen=True)
class CodexMcpResult:
    thread_id: str | None
    output_path: Path
    exit_code: int


class CodexMcpRunner:
    def run(self, request: CodexMcpRequest) -> CodexMcpResult:
        raise NotImplementedError(
            "Codex MCP transport is reserved for the next integration step. "
            "Use CODEX_MODE=exec for the verified local path."
        )

