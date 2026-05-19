from __future__ import annotations

import json
import os
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import httpx

from app.core.config import get_settings
from app.runners.codex_exec import CodexExecRequest, CodexExecRunner
from app.runners.codex_log_parser import extract_thread_id
from app.ui.chainlit_console_state import RequirementDraft


DEFAULT_API_BASE = "http://127.0.0.1:8000"


@dataclass(frozen=True)
class RequirementConsultation:
    advice: str
    thread_id: str | None
    output_path: Path
    json_log_path: Path
    stderr_path: Path
    succeeded: bool


@dataclass(frozen=True)
class TechnicalAdvisorConsultation:
    advice: str
    thread_id: str | None
    output_path: Path
    json_log_path: Path
    stderr_path: Path
    succeeded: bool


class PlatformClient:
    def __init__(self, api_base: str | None = None) -> None:
        self.api_base = (api_base or os.getenv("PLATFORM_API_BASE") or DEFAULT_API_BASE).rstrip("/")

    async def create_run(
        self,
        requirement: str,
        project_path: str | None = None,
        base_ref: str = "HEAD",
    ) -> dict[str, Any]:
        payload = {
            "requirement": requirement,
            "project_path": project_path or os.getenv("CHAINLIT_PROJECT_PATH") or None,
            "base_ref": base_ref,
            "repo_url": None,
        }
        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.post(f"{self.api_base}/api/runs", json=payload)
            response.raise_for_status()
            return response.json()

    async def approve_spec(self, run_id: str, feedback: str | None = None) -> dict[str, Any]:
        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.post(
                f"{self.api_base}/api/runs/{run_id}/approve-spec",
                json={"feedback": feedback or "Spec approved from Chainlit console."},
            )
            response.raise_for_status()
            return response.json()

    async def approve_technical(self, run_id: str, feedback: str | None = None) -> dict[str, Any]:
        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.post(
                f"{self.api_base}/api/runs/{run_id}/approve-technical",
                json={"feedback": feedback or "Technical decisions approved from Chainlit console."},
            )
            response.raise_for_status()
            return response.json()

    async def approve_deploy(self, run_id: str, feedback: str | None = None) -> dict[str, Any]:
        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.post(
                f"{self.api_base}/api/runs/{run_id}/approve-deploy",
                json={"feedback": feedback or "Deployment approved from Chainlit console."},
            )
            response.raise_for_status()
            return response.json()

    async def reject_deploy(self, run_id: str, feedback: str | None = None) -> dict[str, Any]:
        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.post(
                f"{self.api_base}/api/runs/{run_id}/reject-deploy",
                json={"feedback": feedback or "Deployment rejected from Chainlit console."},
            )
            response.raise_for_status()
            return response.json()

    async def list_runs(self, limit: int = 10) -> dict[str, Any]:
        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.get(f"{self.api_base}/api/runs", params={"limit": limit})
            response.raise_for_status()
            return response.json()

    async def get_summary(self, run_id: str) -> dict[str, Any]:
        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.get(f"{self.api_base}/api/runs/{run_id}/summary")
            response.raise_for_status()
            return response.json()

    async def get_codex_log(self, run_id: str) -> dict[str, Any]:
        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.get(f"{self.api_base}/api/runs/{run_id}/codex-log")
            response.raise_for_status()
            return response.json()


class RequirementConsultant:
    def __init__(
        self,
        project_root: Path | None = None,
        artifacts_root: Path | None = None,
        runner: CodexExecRunner | None = None,
    ) -> None:
        settings = get_settings()
        self.settings = settings
        self.project_root = (
            project_root
            or Path(os.getenv("CHAINLIT_PROJECT_PATH") or settings.projects_root).expanduser()
        ).resolve()
        self.artifacts_root = artifacts_root or settings.artifacts_root / "requirement-consultant"
        self.runner = runner or CodexExecRunner()
        self.model = settings.codex_model
        self.sandbox = settings.codex_sandbox

    def build_prompt(self, draft: RequirementDraft, user_message: str) -> str:
        history = []
        for index, message in enumerate(draft.user_messages, start=1):
            history.append(f"用户第 {index} 次输入：\n{message}")
            if index <= len(draft.consultant_messages):
                history.append(f"你第 {index} 次建议：\n{draft.consultant_messages[index - 1]}")
        history_text = "\n\n".join(history) if history else "暂无历史。"
        return "\n".join(
            [
                "你是 Agentic SDLC 的中文需求确认智能体。",
                "",
                "你的职责：",
                "- 帮用户把一个模糊的软件想法问清楚。",
                "- 主动给出技术方向建议，但不要创建任务，也不要替用户直接启动 workflow。",
                "- 当信息不足时，优先提出 3 到 6 个关键问题。",
                "- 当信息足够时，整理成可执行的需求草稿和建议技术方案。",
                "- 明确告诉用户：如果确认，就回复“创建这个任务”。",
                "",
                "输出格式必须是中文 Markdown：",
                "## 需求草稿",
                "## 需要你确认的问题",
                "## 建议技术方向",
                "## 创建前检查",
                "",
                "历史对话：",
                history_text,
                "",
                "用户本轮输入：",
                user_message,
            ]
        )

    def consult(self, draft: RequirementDraft, user_message: str) -> RequirementConsultation:
        consultation_id = str(uuid.uuid4())
        consultation_dir = self.artifacts_root / consultation_id
        consultation_dir.mkdir(parents=True, exist_ok=True)
        output_path = consultation_dir / "advice.md"
        json_log_path = consultation_dir / "advice.jsonl"
        stderr_path = consultation_dir / "advice.stderr.log"
        prompt = self.build_prompt(draft, user_message)
        result = self.runner.run(
            CodexExecRequest(
                cwd=self.project_root,
                prompt=prompt,
                model=self.model,
                sandbox=self.sandbox,
                output_last_message_path=output_path,
                json_log_path=json_log_path,
                stderr_path=stderr_path,
                timeout_seconds=900,
                idle_timeout_seconds=self.settings.codex_exec_idle_timeout_seconds,
                resume_thread_id=draft.thread_id,
            )
        )
        advice = output_path.read_text(encoding="utf-8", errors="replace") if output_path.exists() else ""
        succeeded = result.exit_code == 0 and bool(advice.strip())
        if not succeeded and not advice:
            stderr = stderr_path.read_text(encoding="utf-8", errors="replace") if stderr_path.exists() else ""
            advice = f"需求顾问调用失败，exit_code={result.exit_code}。\n\n{stderr[-2000:]}"
        events = _read_jsonl_events(json_log_path)
        thread_id = extract_thread_id(events) or draft.thread_id
        return RequirementConsultation(
            advice=advice.strip(),
            thread_id=thread_id,
            output_path=output_path,
            json_log_path=json_log_path,
            stderr_path=stderr_path,
            succeeded=succeeded,
        )


class TechnicalAdvisorConsultant:
    def __init__(
        self,
        project_root: Path | None = None,
        artifacts_root: Path | None = None,
        runner: CodexExecRunner | None = None,
    ) -> None:
        settings = get_settings()
        self.settings = settings
        self.project_root = (
            project_root
            or Path(os.getenv("CHAINLIT_PROJECT_PATH") or settings.projects_root).expanduser()
        ).resolve()
        self.artifacts_root = artifacts_root or settings.artifacts_root / "technical-advisor-chat"
        self.runner = runner or CodexExecRunner()
        self.model = settings.codex_model
        self.sandbox = settings.codex_sandbox

    def build_prompt(self, summary: dict[str, Any], user_question: str) -> str:
        run = summary.get("run") or {}
        documents = summary.get("documents") or {}
        technical_decisions = documents.get("technical_decisions") or "暂无技术方案。"
        return "\n".join(
            [
                "你是 Agentic SDLC 的 Codex 技术顾问智能体。",
                "",
                "你的任务边界：",
                "- 只讨论技术方案，不写业务代码。",
                "- 不创建任务，不批准任务，不启动实现 worker。",
                "- 帮用户判断技术选型、架构边界、数据库、权限、部署、测试策略。",
                "- 当用户的问题会影响后续实现时，给出明确推荐、原因、风险和需要确认的问题。",
                "- 如果信息不足，先问最关键的问题；不要编造约束。",
                "",
                "输出格式必须是中文 Markdown：",
                "## 技术判断",
                "## 推荐方案",
                "## 取舍理由",
                "## 风险和约束",
                "## 需要用户确认的问题",
                "## 最终建议",
                "",
                "当前任务：",
                f"- Run ID: {run.get('id') or '-'}",
                f"- 状态: {run.get('status') or '-'}",
                "",
                "原始需求：",
                str(run.get("requirement") or "-"),
                "",
                "当前技术方案文档：",
                technical_decisions,
                "",
                "用户本轮问题：",
                user_question,
            ]
        )

    def consult(
        self,
        summary: dict[str, Any],
        user_question: str,
        thread_id: str | None = None,
    ) -> TechnicalAdvisorConsultation:
        run = summary.get("run") or {}
        run_id = str(run.get("id") or "unknown-run")
        consultation_id = str(uuid.uuid4())
        consultation_dir = self.artifacts_root / run_id / consultation_id
        consultation_dir.mkdir(parents=True, exist_ok=True)
        output_path = consultation_dir / "advice.md"
        json_log_path = consultation_dir / "advice.jsonl"
        stderr_path = consultation_dir / "advice.stderr.log"
        prompt = self.build_prompt(summary, user_question)
        result = self.runner.run(
            CodexExecRequest(
                cwd=self.project_root,
                prompt=prompt,
                model=self.model,
                sandbox=self.sandbox,
                output_last_message_path=output_path,
                json_log_path=json_log_path,
                stderr_path=stderr_path,
                timeout_seconds=900,
                idle_timeout_seconds=self.settings.codex_exec_idle_timeout_seconds,
                resume_thread_id=thread_id,
            )
        )
        advice = output_path.read_text(encoding="utf-8", errors="replace") if output_path.exists() else ""
        succeeded = result.exit_code == 0 and bool(advice.strip())
        if not succeeded and not advice:
            stderr = stderr_path.read_text(encoding="utf-8", errors="replace") if stderr_path.exists() else ""
            advice = f"技术顾问调用失败，exit_code={result.exit_code}。\n\n{stderr[-2000:]}"
        events = _read_jsonl_events(json_log_path)
        next_thread_id = extract_thread_id(events) or thread_id
        return TechnicalAdvisorConsultation(
            advice=advice.strip(),
            thread_id=next_thread_id,
            output_path=output_path,
            json_log_path=json_log_path,
            stderr_path=stderr_path,
            succeeded=succeeded,
        )


def build_confirmed_requirement(draft: RequirementDraft) -> str:
    user_text = "\n\n".join(draft.user_messages).strip()
    consultant_text = (draft.consultant_messages[-1] if draft.consultant_messages else "").strip()
    return "\n".join(
        [
            "# Chainlit Confirmed Requirement",
            "",
            "## 用户原始需求",
            "",
            user_text or "用户未提供原始需求。",
            "",
            "## Codex 需求顾问确认稿",
            "",
            consultant_text or "暂无 Codex 需求顾问确认稿。",
            "",
            "## 执行要求",
            "",
            "- 先生成技术方案并等待用户批准。",
            "- 技术方案批准后生成 Spec，并等待用户批准。",
            "- Spec 批准后再进入 Codex 实现阶段。",
            "- 后续多 Codex worker 需要按拆分任务和允许路径执行。",
        ]
    )


def _read_jsonl_events(path: Path) -> list[dict[str, Any]]:
    events: list[dict[str, Any]] = []
    if not path.exists():
        return events
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            event = json.loads(line)
        except Exception:
            continue
        if isinstance(event, dict):
            events.append(event)
    return events
