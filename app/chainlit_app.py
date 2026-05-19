from __future__ import annotations

import asyncio

import chainlit as cl

from app.chainlit_console import (
    ConsoleSessionState,
    HELP_TEXT,
    PlatformClient,
    RequirementConsultant,
    RequirementDraft,
    TechnicalAdvisorConsultant,
    build_current_task_action_specs,
    build_recent_run_action_specs,
    build_summary_action_specs,
    build_starter_specs,
    build_confirmed_requirement,
    format_document_view,
    format_failure_help,
    format_codex_log,
    format_recent_runs,
    format_summary,
    format_worker_progress,
    parse_console_command,
    resolve_run_id_for_command,
    resolve_technical_advisor_request,
    validate_requirement_text,
)
from app.chainlit_persistence import get_chainlit_data_layer, get_chainlit_login
from app.ui.chainlit_console_contract import normalize_run_summary, resolve_created_run_id


TECHNICAL_ADVISOR_QUESTIONS = [
    ("technical_question_backend", "后端选型", "后端用 FastAPI 还是 Spring Boot？请结合当前任务给出建议。"),
    ("technical_question_database", "数据库选型", "数据库应该用 SQLite、Postgres 还是 MySQL？"),
    ("technical_question_workers", "工人拆分", "这个项目应该怎么拆分前端、后端、测试和部署 worker？"),
]

SESSION_STATE_KEY = "console_state"


@cl.data_layer
def chainlit_data_layer():
    return get_chainlit_data_layer()


@cl.password_auth_callback
async def password_auth_callback(username: str, password: str) -> cl.User | None:
    login = get_chainlit_login()
    if username == login.username and password == login.password:
        return cl.User(identifier=login.username, display_name="本地用户")
    return None


def _actions_from_specs(specs: list[dict]) -> list[cl.Action]:
    return [
        cl.Action(
            name=str(spec["name"]),
            label=str(spec["label"]),
            tooltip=str(spec.get("tooltip") or ""),
            icon=spec.get("icon"),
            payload=dict(spec.get("payload") or {}),
        )
        for spec in specs
    ]


def _console_state() -> ConsoleSessionState:
    value = cl.user_session.get(SESSION_STATE_KEY)
    if isinstance(value, ConsoleSessionState):
        return value
    return ConsoleSessionState.empty()


def _store_console_state(state: ConsoleSessionState) -> ConsoleSessionState:
    cl.user_session.set(SESSION_STATE_KEY, state)
    return state


def _update_console_state(
    *,
    active_run_id: str | None = None,
    requirement_draft: RequirementDraft | None = None,
    technical_advisor_threads: dict[str, str] | None = None,
) -> ConsoleSessionState:
    state = _console_state()
    if active_run_id is not None:
        state.active_run_id = active_run_id
    if requirement_draft is not None:
        state.requirement_draft = requirement_draft
    if technical_advisor_threads is not None:
        state.technical_advisor_threads = technical_advisor_threads
    return _store_console_state(state)


def _active_run_id() -> str | None:
    return _console_state().active_run_id


def _quick_actions(summary: dict | None = None) -> list[cl.Action]:
    if isinstance(summary, dict):
        return _actions_from_specs(build_summary_action_specs(summary))
    return _actions_from_specs(build_current_task_action_specs(has_active_run=bool(_active_run_id())))


def _thread_title(requirement: str) -> str:
    cleaned = " ".join(requirement.split())
    return cleaned[:80] if len(cleaned) > 80 else cleaned


def _summary_requirement(summary: dict, fallback: str | None = None) -> str:
    run = summary.get("run") if isinstance(summary.get("run"), dict) else {}
    return str(run.get("requirement") or fallback or run.get("id") or "")


async def _get_summary(client: PlatformClient, run_id: str) -> dict:
    return normalize_run_summary(await client.get_summary(run_id))


async def _persist_thread_context(
    run_id: str | None = None,
    title: str | None = None,
    requirement_draft: RequirementDraft | None = None,
    technical_advisor_threads: dict[str, str] | None = None,
) -> None:
    state = _update_console_state(
        active_run_id=run_id if run_id is not None else _active_run_id(),
        requirement_draft=requirement_draft,
        technical_advisor_threads=technical_advisor_threads,
    )
    try:
        from chainlit.data import get_data_layer

        data_layer = get_data_layer()
        if data_layer is None:
            return
        await data_layer.update_thread(
            thread_id=cl.context.session.thread_id,
            name=_thread_title(title) if title else None,
            metadata=state.metadata(),
        )
    except Exception:
        return


@cl.set_starters
async def set_starters() -> list[cl.Starter]:
    return [
        cl.Starter(
            label=spec["label"],
            message=spec["message"],
        )
        for spec in build_starter_specs()
    ]


async def _send_action_panel(content: str) -> None:
    await cl.Message(content=content, actions=_quick_actions()).send()


async def _send_summary_message(summary: dict, prefix: str | None = None) -> None:
    content = format_summary(summary)
    if prefix:
        content = f"{prefix}\n\n{content}"
    await cl.Message(content=content, actions=_quick_actions(summary)).send()


async def _show_recent_runs(client: PlatformClient) -> None:
    payload = await client.list_runs()
    specs = build_recent_run_action_specs(payload)
    actions = _actions_from_specs(specs + build_current_task_action_specs(has_active_run=bool(_active_run_id())))
    await cl.Message(content=format_recent_runs(payload), actions=actions).send()


async def _select_run(client: PlatformClient, run_id: str) -> None:
    summary = await _get_summary(client, run_id)
    await _persist_thread_context(run_id, _summary_requirement(summary, run_id))
    await _send_summary_message(summary, prefix=f"已切换到当前任务：`{run_id}`")


async def _send_active_status(client: PlatformClient) -> None:
    run_id, run_id_error = resolve_run_id_for_command("", _active_run_id())
    if run_id_error:
        await cl.Message(content=run_id_error, actions=_quick_actions()).send()
        return
    summary = await _get_summary(client, run_id)
    await _persist_thread_context(run_id, _summary_requirement(summary, run_id))
    await _send_summary_message(summary)


async def _send_active_logs(client: PlatformClient) -> None:
    run_id, run_id_error = resolve_run_id_for_command("", _active_run_id())
    if run_id_error:
        await cl.Message(content=run_id_error, actions=_quick_actions()).send()
        return
    log_payload = await client.get_codex_log(run_id)
    await _persist_thread_context(run_id)
    await cl.Message(content=format_codex_log(log_payload), actions=_quick_actions()).send()


async def _approve_active_technical(client: PlatformClient) -> None:
    run_id, run_id_error = resolve_run_id_for_command("", _active_run_id())
    if run_id_error:
        await cl.Message(content=run_id_error, actions=_quick_actions()).send()
        return
    await client.approve_technical(run_id)
    summary = await _get_summary(client, run_id)
    await _persist_thread_context(run_id, _summary_requirement(summary, run_id))
    await _send_summary_message(summary, prefix="已发送技术方案批准信号。")


async def _approve_active_spec(client: PlatformClient) -> None:
    run_id, run_id_error = resolve_run_id_for_command("", _active_run_id())
    if run_id_error:
        await cl.Message(content=run_id_error, actions=_quick_actions()).send()
        return
    await client.approve_spec(run_id)
    summary = await _get_summary(client, run_id)
    await _persist_thread_context(run_id, _summary_requirement(summary, run_id))
    await _send_summary_message(summary, prefix="已发送 Spec 批准信号。")


async def _approve_active_deploy(client: PlatformClient) -> None:
    run_id, run_id_error = resolve_run_id_for_command("", _active_run_id())
    if run_id_error:
        await cl.Message(content=run_id_error, actions=_quick_actions()).send()
        return
    await client.approve_deploy(run_id)
    summary = await _get_summary(client, run_id)
    await _persist_thread_context(run_id, _summary_requirement(summary, run_id))
    await _send_summary_message(summary, prefix="已发送部署批准信号。")


async def _ask_technical_advisor(client: PlatformClient, question: str) -> None:
    run_id, run_id_error = resolve_run_id_for_command("", _active_run_id())
    if run_id_error:
        await cl.Message(content=run_id_error, actions=_quick_actions()).send()
        return
    summary = await _get_summary(client, run_id)
    await _persist_thread_context(run_id, _summary_requirement(summary, run_id))
    threads = dict(_console_state().technical_advisor_threads)
    previous_thread_id = threads.get(run_id)
    await cl.Message(content="正在调用 Codex 技术顾问分析这个技术问题...").send()
    advisor = TechnicalAdvisorConsultant()
    response = await asyncio.to_thread(advisor.consult, summary, question, previous_thread_id)
    if response.succeeded and response.thread_id:
        threads[run_id] = response.thread_id
        await _persist_thread_context(run_id, technical_advisor_threads=threads)
    await cl.Message(
        content=(
            f"{response.advice}\n\n"
            "---\n"
            f"技术顾问 Thread ID：`{response.thread_id or '-'}`"
        ),
        actions=_quick_actions(summary),
    ).send()


async def _show_technical_advisor_choices() -> None:
    run_id, run_id_error = resolve_run_id_for_command("", _active_run_id())
    if run_id_error:
        await cl.Message(content=run_id_error, actions=_quick_actions()).send()
        return
    specs = [
        {
            "name": name,
            "label": label,
            "tooltip": question,
            "icon": "message-circle-question",
            "payload": {"question": question},
        }
        for name, label, question in TECHNICAL_ADVISOR_QUESTIONS
    ]
    summary = await _get_summary(PlatformClient(), run_id)
    specs.extend(build_summary_action_specs(summary))
    await cl.Message(
        content=(
            f"当前任务：`{run_id}`\n\n"
            "你可以直接在输入框写：`技术顾问 <你的问题>`，"
            "也可以点击下面的常用问题。"
        ),
        actions=_actions_from_specs(specs),
    ).send()


async def _resolve_active_summary(client: PlatformClient) -> tuple[str | None, dict | None]:
    run_id, run_id_error = resolve_run_id_for_command("", _active_run_id())
    if run_id_error:
        await cl.Message(content=run_id_error, actions=_quick_actions()).send()
        return None, None
    summary = await _get_summary(client, run_id)
    await _persist_thread_context(run_id, _summary_requirement(summary, run_id))
    return run_id, summary


async def _show_active_technical_decisions(client: PlatformClient) -> None:
    _, summary = await _resolve_active_summary(client)
    if summary is None:
        return
    documents = summary.get("documents") if isinstance(summary.get("documents"), dict) else {}
    await cl.Message(
        content=format_document_view(
            "技术方案",
            documents.get("technical_decisions"),
            empty_message="暂无技术方案内容。",
            command_hints=["批准技术", "技术顾问 <你的问题>", "状态"],
        ),
        actions=_quick_actions(summary),
    ).send()


async def _show_active_spec_document(client: PlatformClient) -> None:
    _, summary = await _resolve_active_summary(client)
    if summary is None:
        return
    documents = summary.get("documents") if isinstance(summary.get("documents"), dict) else {}
    await cl.Message(
        content=format_document_view(
            "Spec",
            documents.get("spec"),
            empty_message="暂无 Spec 内容。",
            command_hints=["批准", "日志", "状态"],
        ),
        actions=_quick_actions(summary),
    ).send()


async def _show_active_acceptance_report(client: PlatformClient) -> None:
    _, summary = await _resolve_active_summary(client)
    if summary is None:
        return
    documents = summary.get("documents") if isinstance(summary.get("documents"), dict) else {}
    report = (
        documents.get("acceptance_report")
        or documents.get("worker_plan")
        or documents.get("plan")
        or documents.get("review")
    )
    await cl.Message(
        content=format_document_view(
            "结果反馈",
            report,
            empty_message="暂无 Plan、Review 或 Acceptance Report。",
            command_hints=["状态", "日志", "最近"],
        ),
        actions=_quick_actions(summary),
    ).send()


async def _show_active_worker_progress(client: PlatformClient) -> None:
    _, summary = await _resolve_active_summary(client)
    if summary is None:
        return
    await cl.Message(content=format_worker_progress(summary), actions=_quick_actions(summary)).send()


async def _show_active_failure_help(client: PlatformClient) -> None:
    _, summary = await _resolve_active_summary(client)
    if summary is None:
        return
    await cl.Message(content=format_failure_help(summary), actions=_quick_actions(summary)).send()


@cl.on_chat_start
async def on_chat_start() -> None:
    _store_console_state(ConsoleSessionState.empty())
    await cl.Message(
        content=(
            "已连接 Agentic SDLC 中文控制台。\n\n"
            "请直接告诉我你想做什么程序。Codex 需求顾问会先帮你追问、给建议并整理需求；"
            "你确认后再回复 `创建这个任务`，平台才会真正启动 workflow。\n\n"
            "也可以输入 `创建 <需求>` 直接创建任务。创建后这个页面会自动进入当前任务对话，"
            "后续可直接输入 `技术顾问 <你的问题>`、`状态`、`批准技术`。\n\n"
            "页面底部快捷入口会像你手动输入命令一样执行；消息下方按钮也可以直接点击使用。"
        ),
        actions=_quick_actions(),
    ).send()


@cl.on_chat_resume
async def on_chat_resume(thread: dict) -> None:
    _store_console_state(ConsoleSessionState.from_thread(thread))


@cl.on_message
async def on_message(message: cl.Message) -> None:
    command = parse_console_command(message.content)
    client = PlatformClient()

    try:
        if command.action == "help":
            await cl.Message(content=HELP_TEXT, actions=_quick_actions()).send()
            return

        if command.action == "recent":
            await _show_recent_runs(client)
            return

        if command.action == "create":
            if not command.argument:
                await cl.Message(content="请在 `创建` 后面写清楚需求。").send()
                return
            validation_error = validate_requirement_text(command.argument)
            if validation_error:
                await cl.Message(content=validation_error).send()
                return
            created = await client.create_run(command.argument)
            active_run_id = resolve_created_run_id(created)
            if not active_run_id:
                await cl.Message(content="创建成功，但返回结果里缺少 run_id。请刷新最近任务后再选择。").send()
                return
            summary = await _get_summary(client, active_run_id)
            await _persist_thread_context(active_run_id, command.argument)
            await _send_summary_message(summary, prefix=f"已创建并进入当前任务：`{active_run_id}`")
            return

        if command.action == "consult":
            if not command.argument:
                await cl.Message(content="请直接描述你想做什么程序。").send()
                return
            validation_error = validate_requirement_text(command.argument)
            if validation_error:
                await cl.Message(content=validation_error).send()
                return
            draft = _console_state().requirement_draft
            await cl.Message(content="正在调用 Codex 需求顾问分析你的想法...").send()
            consultant = RequirementConsultant()
            response = await asyncio.to_thread(consultant.consult, draft, command.argument)
            if response.succeeded:
                draft.user_messages.append(command.argument)
                draft.consultant_messages.append(response.advice)
                draft.thread_id = response.thread_id
                await _persist_thread_context(title=command.argument, requirement_draft=draft)
            await cl.Message(
                content=(
                    f"{response.advice}\n\n"
                    "---\n"
                    f"需求顾问 Thread ID：`{response.thread_id or '-'}`\n\n"
                    "如果你确认这个方向，回复：`创建这个任务`。\n"
                    "如果还要调整，继续直接输入你的补充要求。"
                ),
                actions=_quick_actions(),
            ).send()
            return

        if command.action == "confirm_create":
            draft = _console_state().requirement_draft
            if not draft.user_messages:
                await cl.Message(content="还没有需求草稿。请先直接输入你想做什么程序。").send()
                return
            requirement = build_confirmed_requirement(draft)
            created = await client.create_run(requirement)
            active_run_id = resolve_created_run_id(created)
            if not active_run_id:
                await cl.Message(content="创建成功，但返回结果里缺少 run_id。请刷新最近任务后再选择。").send()
                return
            summary = await _get_summary(client, active_run_id)
            await _persist_thread_context(
                active_run_id,
                requirement,
                requirement_draft=RequirementDraft(),
            )
            await _send_summary_message(summary, prefix=f"已根据当前需求草稿创建并进入任务：`{active_run_id}`")
            return

        if command.action == "approve_technical":
            run_id, run_id_error = resolve_run_id_for_command(
                command.argument,
                _active_run_id(),
            )
            if run_id_error:
                await cl.Message(content=run_id_error).send()
                return
            await client.approve_technical(run_id)
            summary = await _get_summary(client, run_id)
            await _persist_thread_context(run_id, _summary_requirement(summary, run_id))
            await _send_summary_message(summary, prefix="已发送技术方案批准信号。")
            return

        if command.action == "technical_advisor":
            run_id, question, command_error = resolve_technical_advisor_request(
                command.argument,
                _active_run_id(),
            )
            if command_error:
                await cl.Message(content=command_error).send()
                return
            if not question:
                await cl.Message(content="请写清楚你要问技术顾问的问题。").send()
                return
            summary = await _get_summary(client, run_id)
            await _persist_thread_context(run_id, _summary_requirement(summary, run_id))
            threads = dict(_console_state().technical_advisor_threads)
            previous_thread_id = threads.get(run_id)
            await cl.Message(content="正在调用 Codex 技术顾问分析这个技术问题...").send()
            advisor = TechnicalAdvisorConsultant()
            response = await asyncio.to_thread(
                advisor.consult,
                summary,
                question,
                previous_thread_id,
            )
            if response.succeeded and response.thread_id:
                threads[run_id] = response.thread_id
                await _persist_thread_context(run_id, technical_advisor_threads=threads)
            await cl.Message(
                content=(
                    f"{response.advice}\n\n"
                    "---\n"
                    f"技术顾问 Thread ID：`{response.thread_id or '-'}`\n\n"
                    "如果这个方案可以接受，回复："
                    f"`批准技术 {run_id}`。如果还要继续问，继续输入："
                    f"`技术顾问 {run_id} <你的问题>`。"
                ),
                actions=_quick_actions(summary),
            ).send()
            return

        if command.action == "approve":
            run_id, run_id_error = resolve_run_id_for_command(
                command.argument,
                _active_run_id(),
            )
            if run_id_error:
                await cl.Message(content=run_id_error).send()
                return
            await client.approve_spec(run_id)
            summary = await _get_summary(client, run_id)
            await _persist_thread_context(run_id, _summary_requirement(summary, run_id))
            await _send_summary_message(summary, prefix="已发送批准信号。")
            return

        if command.action == "approve_deploy":
            run_id, run_id_error = resolve_run_id_for_command(
                command.argument,
                _active_run_id(),
            )
            if run_id_error:
                await cl.Message(content=run_id_error).send()
                return
            await client.approve_deploy(run_id)
            summary = await _get_summary(client, run_id)
            await _persist_thread_context(run_id, _summary_requirement(summary, run_id))
            await _send_summary_message(summary, prefix="已发送部署批准信号。")
            return

        if command.action == "reject_deploy":
            run_id, run_id_error = resolve_run_id_for_command(
                command.argument,
                _active_run_id(),
            )
            if run_id_error:
                await cl.Message(content=run_id_error).send()
                return
            await client.reject_deploy(run_id, "Deployment rejected from Chainlit console.")
            summary = await _get_summary(client, run_id)
            await _persist_thread_context(run_id, _summary_requirement(summary, run_id))
            await _send_summary_message(summary, prefix="已发送部署拒绝信号。")
            return

        if command.action == "status":
            run_id, run_id_error = resolve_run_id_for_command(
                command.argument,
                _active_run_id(),
            )
            if run_id_error:
                await cl.Message(content=run_id_error).send()
                return
            summary = await _get_summary(client, run_id)
            await _persist_thread_context(run_id, _summary_requirement(summary, run_id))
            await _send_summary_message(summary)
            return

        if command.action == "logs":
            run_id, run_id_error = resolve_run_id_for_command(
                command.argument,
                _active_run_id(),
            )
            if run_id_error:
                await cl.Message(content=run_id_error).send()
                return
            log_payload = await client.get_codex_log(run_id)
            await _persist_thread_context(run_id)
            await cl.Message(content=format_codex_log(log_payload), actions=_quick_actions()).send()
            return

        await cl.Message(content=HELP_TEXT, actions=_quick_actions()).send()
    except Exception as exc:
        await cl.Message(content=f"操作失败：{exc}", actions=_quick_actions()).send()


@cl.action_callback("show_recent_runs")
async def on_show_recent_runs(action: cl.Action) -> None:
    await _show_recent_runs(PlatformClient())


@cl.action_callback("select_run")
async def on_select_run(action: cl.Action) -> None:
    run_id = str((action.payload or {}).get("run_id") or "")
    if not run_id:
        await cl.Message(content="这个任务按钮缺少 run_id，请点 `最近任务` 重新选择。", actions=_quick_actions()).send()
        return
    await _select_run(PlatformClient(), run_id)


@cl.action_callback("show_status")
async def on_show_status(action: cl.Action) -> None:
    await _send_active_status(PlatformClient())


@cl.action_callback("show_logs")
async def on_show_logs(action: cl.Action) -> None:
    await _send_active_logs(PlatformClient())


@cl.action_callback("show_technical_decisions")
async def on_show_technical_decisions(action: cl.Action) -> None:
    await _show_active_technical_decisions(PlatformClient())


@cl.action_callback("show_spec_document")
async def on_show_spec_document(action: cl.Action) -> None:
    await _show_active_spec_document(PlatformClient())


@cl.action_callback("show_acceptance_report")
async def on_show_acceptance_report(action: cl.Action) -> None:
    await _show_active_acceptance_report(PlatformClient())


@cl.action_callback("show_worker_progress")
async def on_show_worker_progress(action: cl.Action) -> None:
    await _show_active_worker_progress(PlatformClient())


@cl.action_callback("show_failure_help")
async def on_show_failure_help(action: cl.Action) -> None:
    await _show_active_failure_help(PlatformClient())


@cl.action_callback("approve_technical")
async def on_approve_technical(action: cl.Action) -> None:
    await _approve_active_technical(PlatformClient())


@cl.action_callback("approve_spec")
async def on_approve_spec(action: cl.Action) -> None:
    await _approve_active_spec(PlatformClient())


@cl.action_callback("approve_deploy")
async def on_approve_deploy(action: cl.Action) -> None:
    await _approve_active_deploy(PlatformClient())


@cl.action_callback("ask_technical_advisor")
async def on_ask_technical_advisor(action: cl.Action) -> None:
    await _show_technical_advisor_choices()


@cl.action_callback("technical_question_backend")
@cl.action_callback("technical_question_database")
@cl.action_callback("technical_question_workers")
async def on_technical_question(action: cl.Action) -> None:
    question = str((action.payload or {}).get("question") or "")
    if not question:
        await cl.Message(content="这个技术问题按钮缺少问题内容。", actions=_quick_actions()).send()
        return
    await _ask_technical_advisor(PlatformClient(), question)
