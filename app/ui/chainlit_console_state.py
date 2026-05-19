from __future__ import annotations

import json
import re
from dataclasses import dataclass
from typing import Any


REQUIREMENT_THREAD_ID_PATTERN = re.compile(r"需求顾问 Thread ID：`([^`]+)`")
REQUIREMENT_ADVICE_SEPARATOR = "\n\n---\n需求顾问 Thread ID"


@dataclass
class RequirementDraft:
    user_messages: list[str]
    consultant_messages: list[str]
    thread_id: str | None = None

    def __init__(
        self,
        user_messages: list[str] | None = None,
        consultant_messages: list[str] | None = None,
        thread_id: str | None = None,
    ) -> None:
        self.user_messages = user_messages or []
        self.consultant_messages = consultant_messages or []
        self.thread_id = thread_id


@dataclass
class ConsoleSessionState:
    requirement_draft: RequirementDraft
    technical_advisor_threads: dict[str, str]
    active_run_id: str | None = None

    @classmethod
    def empty(cls) -> ConsoleSessionState:
        return cls(
            requirement_draft=RequirementDraft(),
            technical_advisor_threads={},
            active_run_id=None,
        )

    @classmethod
    def from_thread(cls, thread: dict[str, Any]) -> ConsoleSessionState:
        metadata = _thread_metadata(thread)
        raw_threads = metadata.get("technical_advisor_threads")
        threads = (
            {str(key): str(value) for key, value in raw_threads.items() if key and value}
            if isinstance(raw_threads, dict)
            else {}
        )
        active_run_id = metadata.get("active_run_id")
        return cls(
            requirement_draft=requirement_draft_from_thread(thread),
            technical_advisor_threads=threads,
            active_run_id=str(active_run_id) if active_run_id else None,
        )

    def metadata(self) -> dict[str, Any]:
        metadata = {
            "requirement_draft": requirement_draft_to_metadata(self.requirement_draft),
            "technical_advisor_threads": dict(self.technical_advisor_threads),
        }
        if self.active_run_id:
            metadata["active_run_id"] = self.active_run_id
        return metadata


def requirement_draft_to_metadata(draft: RequirementDraft) -> dict[str, Any]:
    return {
        "user_messages": list(draft.user_messages),
        "consultant_messages": list(draft.consultant_messages),
        "thread_id": draft.thread_id,
    }


def _metadata_to_requirement_draft(raw: Any) -> RequirementDraft:
    if not isinstance(raw, dict):
        return RequirementDraft()
    user_messages = raw.get("user_messages") if isinstance(raw.get("user_messages"), list) else []
    consultant_messages = (
        raw.get("consultant_messages") if isinstance(raw.get("consultant_messages"), list) else []
    )
    thread_id = raw.get("thread_id") if raw.get("thread_id") else None
    return RequirementDraft(
        user_messages=[str(message) for message in user_messages],
        consultant_messages=[str(message) for message in consultant_messages],
        thread_id=str(thread_id) if thread_id else None,
    )


def _thread_metadata(thread: dict[str, Any]) -> dict[str, Any]:
    metadata = thread.get("metadata") or {}
    if isinstance(metadata, str):
        try:
            parsed = json.loads(metadata)
        except json.JSONDecodeError:
            return {}
        return parsed if isinstance(parsed, dict) else {}
    return metadata if isinstance(metadata, dict) else {}


def _extract_requirement_thread_id(output: str) -> str | None:
    match = REQUIREMENT_THREAD_ID_PATTERN.search(output)
    if match is None:
        return None
    thread_id = match.group(1).strip()
    return thread_id if thread_id and thread_id != "-" else None


def _extract_requirement_advice(output: str) -> str:
    if REQUIREMENT_ADVICE_SEPARATOR in output:
        return output.split(REQUIREMENT_ADVICE_SEPARATOR, 1)[0].strip()
    return output.strip()


def _requirement_draft_from_steps(steps: list[dict[str, Any]]) -> RequirementDraft:
    from app.ui.chainlit_console_commands import parse_console_command

    draft = RequirementDraft()
    pending_user_message: str | None = None
    ordered_steps = sorted(steps, key=lambda step: str(step.get("createdAt") or ""))
    for step in ordered_steps:
        step_type = str(step.get("type") or "")
        output = str(step.get("output") or "")
        if step_type == "user_message":
            command = parse_console_command(output)
            pending_user_message = command.argument if command.action == "consult" else None
            continue
        if step_type != "assistant_message" or pending_user_message is None:
            continue
        if "需求顾问调用失败" in output:
            pending_user_message = None
            continue
        thread_id = _extract_requirement_thread_id(output)
        if thread_id is None:
            continue
        advice = _extract_requirement_advice(output)
        if not advice:
            pending_user_message = None
            continue
        draft.user_messages.append(pending_user_message)
        draft.consultant_messages.append(advice)
        draft.thread_id = thread_id
        pending_user_message = None
    return draft


def requirement_draft_from_thread(thread: dict[str, Any]) -> RequirementDraft:
    metadata = _thread_metadata(thread)
    draft = _metadata_to_requirement_draft(metadata.get("requirement_draft"))
    if draft.user_messages or draft.consultant_messages or draft.thread_id:
        return draft
    steps = thread.get("steps") if isinstance(thread.get("steps"), list) else []
    return _requirement_draft_from_steps(steps)
