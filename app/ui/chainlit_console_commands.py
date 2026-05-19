from __future__ import annotations

import re
from dataclasses import dataclass


RUN_ID_PATTERN = re.compile(
    r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$"
)


@dataclass(frozen=True)
class ConsoleCommand:
    action: str
    argument: str = ""


def _is_natural_language_status_query(content: str) -> bool:
    compact = re.sub(r"\s+", "", content).lower().strip()
    if not compact or len(compact) > 80:
        return False
    if compact.startswith(("创建", "新建", "做一个", "做个", "开发", "实现", "技术顾问", "问技术")):
        return False

    progress_markers = (
        "执行到哪里",
        "执行到那里",
        "执行到哪",
        "进行到哪里",
        "进行到那里",
        "进行到哪",
        "做到哪里",
        "做到那里",
        "做到哪",
        "跑到哪里",
        "跑到那里",
        "跑到哪",
        "走到哪里",
        "走到那里",
        "走到哪",
        "到哪一步",
        "到哪里了",
        "到那里了",
        "进度怎么样",
        "进度如何",
        "当前进度",
        "任务进度",
        "项目进度",
        "卡住",
        "卡在哪里",
        "卡在那里",
        "卡在哪",
        "跑完了吗",
        "执行完了吗",
        "完成了吗",
        "完成了没",
    )
    if any(marker in compact for marker in progress_markers):
        return True

    status_markers = ("当前任务状态", "这个任务状态", "当前项目状态", "这个项目状态", "现在状态")
    return any(marker in compact for marker in status_markers)


class ConsoleCommandParser:
    def __init__(self) -> None:
        self.command_map = {
            "帮助": "help",
            "help": "help",
            "最近": "recent",
            "列表": "recent",
            "runs": "recent",
            "状态": "status",
            "status": "status",
            "批准技术": "approve_technical",
            "批准方案": "approve_technical",
            "approve-technical": "approve_technical",
            "批准部署": "approve_deploy",
            "approve-deploy": "approve_deploy",
            "拒绝部署": "reject_deploy",
            "reject-deploy": "reject_deploy",
            "技术顾问": "technical_advisor",
            "问技术": "technical_advisor",
            "tech": "technical_advisor",
            "批准": "approve",
            "approve": "approve",
            "日志": "logs",
            "log": "logs",
            "logs": "logs",
            "创建": "create",
            "新建": "create",
            "create": "create",
            "直接创建": "create",
        }

    def parse(self, message: str) -> ConsoleCommand:
        content = message.strip()
        if not content:
            return ConsoleCommand(action="help")
        if set(content) <= {"?", "？"}:
            return ConsoleCommand(action="help")
        if content in {"创建这个任务", "确认创建", "开始执行", "开始这个任务"}:
            return ConsoleCommand(action="confirm_create")
        if re.sub(r"\s+", "", content).lower() in {"批准spec", "approvespec"}:
            return ConsoleCommand(action="approve")
        if _is_natural_language_status_query(content):
            return ConsoleCommand(action="status")

        match = re.match(r"^(\S+)(?:\s+([\s\S]+))?$", content)
        if match is None:
            return ConsoleCommand(action="consult", argument=content)

        verb = match.group(1).lower()
        argument = (match.group(2) or "").strip()
        action = self.command_map.get(verb)
        if action:
            return ConsoleCommand(action=action, argument=argument)
        return ConsoleCommand(action="consult", argument=content)


_COMMAND_PARSER = ConsoleCommandParser()


def parse_console_command(message: str) -> ConsoleCommand:
    return _COMMAND_PARSER.parse(message)


def parse_run_question(argument: str) -> tuple[str, str]:
    match = re.match(r"^(\S+)\s+([\s\S]+)$", argument.strip())
    if match is None:
        return argument.strip(), ""
    return match.group(1).strip(), match.group(2).strip()


def validate_run_id_for_command(run_id: str) -> str | None:
    normalized = run_id.strip()
    if normalized in {"<run_id>", "{run_id}", "run_id", "你的run_id"}:
        return "请把 `<run_id>` 替换成真实任务 ID。可以输入 `最近` 查看最近任务。"
    if "<" in normalized or ">" in normalized:
        return "run_id 里不能包含尖括号。请使用真实任务 ID，例如 `15676561-612f-48ce-8ff4-e3ca14d9e0c2`。"
    return None


def resolve_run_id_for_command(argument: str, active_run_id: str | None) -> tuple[str, str | None]:
    run_id = argument.strip() or (active_run_id or "")
    if not run_id:
        return "", "当前页面还没有绑定任务。请先创建任务，或输入 `最近` 选择一个任务。"
    return run_id, validate_run_id_for_command(run_id)


def resolve_technical_advisor_request(
    argument: str,
    active_run_id: str | None,
) -> tuple[str, str, str | None]:
    content = argument.strip()
    if not content:
        return "", "", "请直接输入技术问题，例如：`技术顾问 后端用 FastAPI 还是 Spring Boot？`。"

    first, rest = parse_run_question(content)
    if rest:
        run_id_error = validate_run_id_for_command(first)
        if run_id_error:
            return first, rest, run_id_error
        if RUN_ID_PATTERN.match(first) or first == active_run_id:
            return first, rest, None
        if active_run_id:
            return active_run_id, content, None
        return first, rest, None

    if RUN_ID_PATTERN.match(first):
        return first, "", "请在 run_id 后面写清楚技术问题。"
    if active_run_id:
        return active_run_id, content, None
    return "", "", "当前页面还没有绑定任务。请先创建任务，或使用：`技术顾问 <run_id> <问题>`。"


def validate_requirement_text(requirement: str) -> str | None:
    if len(requirement.strip()) < 3:
        return "请写清楚任务需求，至少 3 个字符。输入 `帮助` 可以查看命令。"
    return None
