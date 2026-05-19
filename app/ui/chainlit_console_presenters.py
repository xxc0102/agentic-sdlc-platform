from __future__ import annotations

from typing import Any

from app.ui.chainlit_console_contract import (
    normalize_codex_payload,
    normalize_run_summary,
    normalize_runs_payload,
)


def _short_label(value: str, limit: int = 22) -> str:
    cleaned = " ".join(str(value).split())
    if len(cleaned) <= limit:
        return cleaned
    return cleaned[: limit - 1] + "…"


def _short_text(value: str, limit: int = 160) -> str:
    cleaned = " ".join(str(value).split())
    if len(cleaned) <= limit:
        return cleaned
    return cleaned[: limit - 1] + "…"


def build_recent_run_action_specs(payload: dict[str, Any], limit: int = 8) -> list[dict[str, Any]]:
    payload = normalize_runs_payload(payload)
    specs = []
    for run in (payload.get("runs") or [])[:limit]:
        run_id = str(run.get("id") or "")
        if not run_id:
            continue
        requirement = str(run.get("requirement") or run_id)
        status = str(run.get("status_label") or run.get("status") or "-")
        specs.append(
            {
                "name": "select_run",
                "label": _short_label(requirement),
                "tooltip": f"切换到 {status} · {run_id[:8]}",
                "icon": "history",
                "payload": {"run_id": run_id},
            }
        )
    return specs


def build_current_task_action_specs(has_active_run: bool) -> list[dict[str, Any]]:
    active_tooltip = "对当前任务执行"
    inactive_tooltip = "请先创建任务或从最近任务中选择"
    task_tooltip = active_tooltip if has_active_run else inactive_tooltip
    return [
        {
            "name": "show_recent_runs",
            "label": "最近任务",
            "tooltip": "选择之前创建过的任务",
            "icon": "list",
            "payload": {},
        },
        {
            "name": "show_status",
            "label": "状态",
            "tooltip": task_tooltip,
            "icon": "activity",
            "payload": {},
        },
        {
            "name": "ask_technical_advisor",
            "label": "技术顾问",
            "tooltip": task_tooltip,
            "icon": "messages-square",
            "payload": {},
        },
        {
            "name": "approve_technical",
            "label": "批准技术",
            "tooltip": task_tooltip,
            "icon": "check-circle",
            "payload": {},
        },
        {
            "name": "approve_spec",
            "label": "批准 Spec",
            "tooltip": task_tooltip,
            "icon": "badge-check",
            "payload": {},
        },
        {
            "name": "approve_deploy",
            "label": "批准部署",
            "tooltip": task_tooltip,
            "icon": "rocket",
            "payload": {},
        },
        {
            "name": "show_logs",
            "label": "日志",
            "tooltip": task_tooltip,
            "icon": "terminal",
            "payload": {},
        },
    ]


def _build_contextual_action_specs(has_active_run: bool) -> list[dict[str, Any]]:
    task_tooltip = "对当前任务执行" if has_active_run else "请先创建任务或从最近任务中选择"
    return build_current_task_action_specs(has_active_run) + [
        {
            "name": "show_technical_decisions",
            "label": "技术方案",
            "tooltip": task_tooltip,
            "icon": "file-text",
            "payload": {},
        },
        {
            "name": "show_spec_document",
            "label": "查看 Spec",
            "tooltip": task_tooltip,
            "icon": "scroll-text",
            "payload": {},
        },
        {
            "name": "show_acceptance_report",
            "label": "结果反馈",
            "tooltip": task_tooltip,
            "icon": "file-check",
            "payload": {},
        },
        {
            "name": "show_worker_progress",
            "label": "Worker 执行",
            "tooltip": task_tooltip,
            "icon": "blocks",
            "payload": {},
        },
        {
            "name": "show_failure_help",
            "label": "失败排查",
            "tooltip": task_tooltip,
            "icon": "siren",
            "payload": {},
        },
    ]


def build_summary_action_specs(payload: dict[str, Any]) -> list[dict[str, Any]]:
    payload = normalize_run_summary(payload)
    run = payload.get("run") if isinstance(payload.get("run"), dict) else {}
    status = str(run.get("status") or "")
    specs_by_name = {spec["name"]: spec for spec in _build_contextual_action_specs(has_active_run=True)}
    if status == "technical_review":
        order = [
            "show_technical_decisions",
            "approve_technical",
            "ask_technical_advisor",
            "show_logs",
            "show_status",
            "show_recent_runs",
            "approve_spec",
        ]
    elif status == "spec_waiting":
        order = [
            "show_spec_document",
            "approve_spec",
            "show_logs",
            "show_status",
            "show_recent_runs",
            "ask_technical_advisor",
            "approve_technical",
        ]
    elif status == "deploy_waiting":
        order = [
            "approve_deploy",
            "show_acceptance_report",
            "show_logs",
            "show_status",
            "show_worker_progress",
            "show_recent_runs",
            "ask_technical_advisor",
            "approve_technical",
            "approve_spec",
        ]
    elif status in {"failed", "cancelled", "temporal_start_failed"}:
        order = [
            "show_logs",
            "show_worker_progress",
            "show_failure_help",
            "show_status",
            "show_recent_runs",
            "ask_technical_advisor",
            "approve_technical",
            "approve_spec",
        ]
    elif status == "completed":
        order = [
            "show_acceptance_report",
            "show_logs",
            "show_status",
            "show_worker_progress",
            "show_recent_runs",
            "ask_technical_advisor",
        ]
    elif status == "worker_executing":
        order = [
            "show_worker_progress",
            "show_logs",
            "show_status",
            "show_recent_runs",
            "ask_technical_advisor",
            "approve_technical",
            "approve_spec",
        ]
    else:
        order = [
            "show_status",
            "show_logs",
            "show_worker_progress",
            "ask_technical_advisor",
            "approve_technical",
            "approve_spec",
            "show_recent_runs",
        ]
    return [specs_by_name[name] for name in order if name in specs_by_name]


def build_starter_specs() -> list[dict[str, str]]:
    return [
        {
            "label": "最近任务",
            "message": "最近",
        },
        {
            "label": "当前状态",
            "message": "状态",
        },
        {
            "label": "查看日志",
            "message": "日志",
        },
        {
            "label": "问技术顾问",
            "message": "技术顾问 后端用 FastAPI 还是 Spring Boot？",
        },
        {
            "label": "批准技术",
            "message": "批准技术",
        },
        {
            "label": "批准 Spec",
            "message": "批准",
        },
    ]


def _summary_worker_lines(worker_tasks: list[dict[str, Any]]) -> list[str]:
    lines: list[str] = []
    for task in worker_tasks:
        label = str(task.get("codex_label") or f"Codex #{task.get('sequence') or '?'}")
        role = str(task.get("role") or "-")
        status = str(task.get("status_label") or task.get("status") or "-")
        thread_id = str(task.get("thread_id") or "-")
        lines.append(f"- {label} `{role}`：{status}，Thread：`{thread_id}`")
        snapshot = task.get("execution_snapshot") if isinstance(task.get("execution_snapshot"), dict) else {}
        latest_event = str(snapshot.get("latest_event") or task.get("last_summary") or "").strip()
        if latest_event:
            lines.append(f"  最近事件：{_short_text(latest_event)}")
    return lines


def _summary_guidance(payload: dict[str, Any], worker_tasks: list[dict[str, Any]]) -> tuple[str, list[str]]:
    run = payload.get("run") if isinstance(payload.get("run"), dict) else {}
    status = str(run.get("status") or "")
    if status == "technical_review":
        return (
            "下一步建议：",
            [
                "先查看技术方案，再决定是否批准。",
                "可直接输入：`批准技术`。",
                "如果还要继续权衡方案，输入：`技术顾问 <你的问题>`。",
            ],
        )
    if status == "spec_waiting":
        return (
            "下一步建议：",
            [
                "先核对 Spec 范围、拆分和验收条件。",
                "确认无误后直接输入：`批准`。",
                "需要回看实现上下文时，输入：`日志`。",
            ],
        )
    if status == "deploy_waiting":
        return (
            "下一步建议：",
            [
                "先查看部署计划，确认服务器、目录、端口和健康检查地址。",
                "确认无误后直接输入：`批准部署`。",
                "如果暂时不部署，输入：`拒绝部署 <原因>`。",
            ],
        )
    if status in {"failed", "cancelled", "temporal_start_failed"}:
        guidance = [
            "优先输入 `日志` 查看 Codex stderr / JSONL。",
            "再对照失败 gate、Temporal 流程和 worker 最近事件定位问题。",
        ]
        if worker_tasks:
            guidance.append("如果问题在某个 worker 上，优先检查对应 Thread ID 和最近事件。")
        return ("失败排查：", guidance)
    if status == "completed":
        return (
            "下一步建议：",
            [
                "先查看结果反馈、改动文件和 Acceptance Report。",
                "需要复盘实现过程时，输入：`日志` 查看 Codex 输出。",
            ],
        )
    if status == "worker_executing":
        return (
            "下一步建议：",
            [
                "重点盯 worker 执行卡片和最近事件，确认是否有阻塞。",
                "需要深入排查时，输入：`日志` 查看主 Codex 会话输出。",
            ],
        )
    return (
        "下一步建议：",
        [
            "可继续输入 `状态` 刷新当前任务。",
            "需要查看执行细节时，输入：`日志`。",
        ],
    )


def _summary_navigation_lines(payload: dict[str, Any], worker_tasks: list[dict[str, Any]]) -> list[str]:
    run = payload.get("run") if isinstance(payload.get("run"), dict) else {}
    trace = payload.get("trace") if isinstance(payload.get("trace"), dict) else {}
    codex = payload.get("codex") if isinstance(payload.get("codex"), dict) else {}
    session = codex.get("session") if isinstance(codex.get("session"), dict) else {}
    lines = []
    run_id = str(trace.get("run_id") or run.get("id") or "").strip()
    if run_id:
        lines.append(f"- Run ID：`{run_id}`")
    workflow_id = str(trace.get("temporal_workflow_id") or run.get("temporal_workflow_id") or "").strip()
    if workflow_id:
        lines.append(f"- Temporal Workflow：`{workflow_id}`")
    thread_id = str(session.get("thread_id") or trace.get("thread_id") or "").strip()
    if thread_id:
        lines.append(f"- Codex Thread：`{thread_id}`")
    failed_worker = next(
        (
            task
            for task in worker_tasks
            if str(task.get("status") or "") in {"failed", "running"}
            and str(task.get("thread_id") or "").strip()
        ),
        None,
    )
    if failed_worker is not None:
        lines.append(
            "- 重点 Worker："
            f"`{failed_worker.get('role') or '-'} / {str(failed_worker.get('thread_id') or '-').strip()}`"
        )
    return lines


def _summary_focus(payload: dict[str, Any], worker_tasks: list[dict[str, Any]]) -> tuple[str, list[str]]:
    run = payload.get("run") if isinstance(payload.get("run"), dict) else {}
    documents = payload.get("documents") if isinstance(payload.get("documents"), dict) else {}
    status = str(run.get("status") or "")
    if status == "technical_review":
        has_document = bool(str(documents.get("technical_decisions") or "").strip())
        body = "技术方案已生成，先核对选型、边界和风险，再决定是否批准。"
        if not has_document:
            body = "技术方案阶段已开始，但技术文档还未写入，请先刷新状态或查看日志。"
        return ("当前焦点：", [f"- 技术方案：{body}"])
    if status == "spec_waiting":
        return ("当前焦点：", ["- Spec：先看范围、任务拆分和验收条件，再决定是否批准。"])
    if status == "deploy_waiting":
        return ("当前焦点：", ["- 部署计划：先确认香港服务器、远程目录、端口映射和健康检查。"])
    if status in {"failed", "cancelled", "temporal_start_failed"}:
        body = "任务执行中断，先看主 Codex 日志，再回到 Worker 和 Temporal 轨迹排查。"
        if worker_tasks:
            body = "任务执行中断，优先关注失败/运行中的 Worker、其 Thread ID 和最近事件。"
        return ("当前焦点：", [f"- 失败排查：{body}"])
    if status == "completed":
        return ("当前焦点：", ["- 结果反馈：先看 Acceptance Report、改动文件和 Gate 结果。"])
    if status == "worker_executing":
        return ("当前焦点：", ["- Worker 执行：优先确认阻塞点、依赖关系和最近事件。"])
    return ("当前焦点：", ["- 当前状态：先刷新状态，再根据阶段决定是否查看日志或继续提问。"])


def _summary_command_lines(payload: dict[str, Any]) -> list[str]:
    run = payload.get("run") if isinstance(payload.get("run"), dict) else {}
    status = str(run.get("status") or "")
    if status == "technical_review":
        return ["- `批准技术`", "- `技术顾问 <你的问题>`", "- `日志`", "- `状态`"]
    if status == "spec_waiting":
        return ["- `批准`", "- `日志`", "- `状态`", "- `技术顾问 <你的问题>`"]
    if status == "deploy_waiting":
        return ["- `批准部署`", "- `拒绝部署 <原因>`", "- `日志`", "- `状态`"]
    if status in {"failed", "cancelled", "temporal_start_failed"}:
        return ["- `日志`", "- `状态`", "- `技术顾问 <你的问题>`"]
    if status == "completed":
        return ["- `状态`", "- `日志`", "- `最近`"]
    return ["- `状态`", "- `日志`", "- `最近`"]


def format_recent_runs(payload: dict[str, Any]) -> str:
    payload = normalize_runs_payload(payload)
    runs = payload.get("runs", [])
    if not runs:
        return "暂无任务。"
    lines = ["最近任务：", "", "点击下方任务按钮可以切换当前任务；也可以复制 run_id 显式使用。"]
    for run in runs:
        lines.append(
            f"- `{run['id']}` `{run.get('status_label') or run['status']}` {run['requirement']}"
        )
    return "\n".join(lines)


def format_summary(payload: dict[str, Any]) -> str:
    payload = normalize_run_summary(payload)
    run = payload["run"]
    changed = payload.get("changed_files") or []
    gates = payload.get("gate_summary") or {}
    ai_summary = payload.get("ai_summary") or {}
    worker_tasks = payload.get("worker_tasks") or run.get("worker_tasks") or []
    lines = [
        f"任务：`{run['id']}`",
        f"状态：{payload.get('status_label', run['status'])}",
        f"Gate：{gates.get('passed', 0)} / {gates.get('total', 0)}",
        f"改动文件：{', '.join(changed) if changed else '暂无'}",
    ]
    focus_title, focus_lines = _summary_focus(payload, worker_tasks)
    if focus_lines:
        lines.extend(["", focus_title, *focus_lines])
    command_lines = _summary_command_lines(payload)
    if command_lines:
        lines.extend(["", "推荐命令：", *command_lines])
    guidance_title, guidance_lines = _summary_guidance(payload, worker_tasks)
    if guidance_lines:
        lines.extend(["", guidance_title, *[f"- {line}" for line in guidance_lines]])
    if worker_tasks:
        lines.extend(["", "Codex 执行：", *_summary_worker_lines(worker_tasks)])
    navigation_lines = _summary_navigation_lines(payload, worker_tasks)
    if navigation_lines:
        lines.extend(["", "日志导航：", *navigation_lines])
    summary_markdown = ai_summary.get("summary_markdown")
    if summary_markdown:
        lines.extend(["", summary_markdown])
    return "\n".join(lines)


def format_codex_log(payload: dict[str, Any], max_lines: int = 80) -> str:
    payload = normalize_codex_payload(payload)
    lines = payload.get("jsonl_lines") or []
    stderr = payload.get("stderr") or ""
    output = payload.get("output") or ""
    chunks = []
    if lines:
        chunks.append("最近 JSONL：\n```jsonl\n" + "\n".join(lines[-max_lines:]) + "\n```")
    if stderr:
        chunks.append("STDERR：\n```text\n" + stderr[-4000:] + "\n```")
    if output:
        chunks.append("最终回答：\n" + output)
    return "\n\n".join(chunks) or "暂无 Codex 日志。"


def format_document_view(
    title: str,
    content: str | None,
    *,
    empty_message: str,
    command_hints: list[str] | None = None,
) -> str:
    body = (content or "").strip() or empty_message
    lines = [f"{title}：", "", body]
    if command_hints:
        lines.extend(["", "可继续输入：", *[f"- `{command}`" for command in command_hints]])
    return "\n".join(lines)


def format_worker_progress(payload: dict[str, Any]) -> str:
    payload = normalize_run_summary(payload)
    run = payload.get("run") if isinstance(payload.get("run"), dict) else {}
    worker_tasks = payload.get("worker_tasks") or run.get("worker_tasks") or []
    lines = [
        f"任务：`{run.get('id') or '-'}`",
        f"状态：{payload.get('status_label') or run.get('status') or '-'}",
    ]
    if not worker_tasks:
        lines.append("")
        lines.append("暂无 Worker 计划或执行记录。")
        return "\n".join(lines)
    lines.extend(["", "Codex 执行：", *_summary_worker_lines(worker_tasks)])
    navigation_lines = _summary_navigation_lines(payload, worker_tasks)
    if navigation_lines:
        lines.extend(["", "日志导航：", *navigation_lines])
    return "\n".join(lines)


def format_failure_help(payload: dict[str, Any]) -> str:
    payload = normalize_run_summary(payload)
    worker_tasks = payload.get("worker_tasks") or payload.get("run", {}).get("worker_tasks") or []
    title, guidance_lines = _summary_guidance(payload, worker_tasks)
    lines = [title, *[f"- {line}" for line in guidance_lines]]
    if worker_tasks:
        lines.extend(["", "Codex 执行：", *_summary_worker_lines(worker_tasks)])
    navigation_lines = _summary_navigation_lines(payload, worker_tasks)
    if navigation_lines:
        lines.extend(["", "日志导航：", *navigation_lines])
    return "\n".join(lines)


HELP_TEXT = """中文对话式控制台可用命令：

- 直接输入你的想法：由 Codex 需求顾问先追问、建议和整理需求
- `创建这个任务`：确认当前需求草稿，并正式创建平台任务
- `创建 <需求>` / `直接创建 <需求>`：跳过需求顾问，直接创建并进入当前任务
- `技术顾问 <问题>`：让 Codex 技术顾问围绕当前任务的技术方案回答问题
- `批准技术`：批准当前任务的技术方案，继续生成 Spec
- `批准`：批准当前任务的 Spec，继续执行 Codex
- `批准部署`：批准当前任务部署到配置的服务器
- `拒绝部署 <原因>`：拒绝当前任务的真实部署
- `状态`：查看当前任务状态、gate、改动文件和总结
- `日志`：查看当前任务 Codex JSONL / stderr / 最终回答
- 上面命令也支持显式 run_id，例如：`状态 <run_id>`、`技术顾问 <run_id> <问题>`
- `最近`：查看最近任务
"""
