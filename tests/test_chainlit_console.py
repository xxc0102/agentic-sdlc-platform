from __future__ import annotations

from app.chainlit_console import (
    ConsoleSessionState,
    RequirementConsultant,
    RequirementDraft,
    TechnicalAdvisorConsultant,
    build_current_task_action_specs,
    build_recent_run_action_specs,
    build_summary_action_specs,
    build_starter_specs,
    build_confirmed_requirement,
    format_recent_runs,
    parse_run_question,
    parse_console_command,
    requirement_draft_from_thread,
    requirement_draft_to_metadata,
    resolve_run_id_for_command,
    resolve_technical_advisor_request,
    validate_run_id_for_command,
    validate_requirement_text,
)


def test_parse_create_command():
    command = parse_console_command("直接创建 给 README.md 增加说明")

    assert command.action == "create"
    assert command.argument == "给 README.md 增加说明"


def test_create_command_can_create_directly_from_chat_page():
    command = parse_console_command("创建 做一个点餐系统")

    assert command.action == "create"
    assert command.argument == "做一个点餐系统"


def test_plain_text_defaults_to_codex_requirement_consultation():
    command = parse_console_command("给 README.md 增加说明")

    assert command.action == "consult"
    assert command.argument == "给 README.md 增加说明"


def test_natural_language_progress_questions_use_current_task_status():
    for text in [
        "这个项目执行到哪里了？",
        "这个任务现在到哪一步了",
        "当前任务进度怎么样？",
        "它是不是卡住了？",
        "现在跑到哪一步了",
    ]:
        command = parse_console_command(text)

        assert command.action == "status"
        assert command.argument == ""


def test_confirm_create_command_waits_for_existing_draft():
    command = parse_console_command("创建这个任务")

    assert command.action == "confirm_create"
    assert command.argument == ""


def test_parse_run_specific_commands():
    assert parse_console_command("状态 abc").action == "status"
    assert parse_console_command("批准 abc").action == "approve"
    approve_spec = parse_console_command("批准 Spec")
    assert approve_spec.action == "approve"
    assert approve_spec.argument == ""
    assert parse_console_command("批准技术 abc").action == "approve_technical"
    assert parse_console_command("批准部署 abc").action == "approve_deploy"
    assert parse_console_command("拒绝部署 abc").action == "reject_deploy"
    assert parse_console_command("技术顾问 abc 应该用 FastAPI 还是 Spring Boot？").action == "technical_advisor"
    assert parse_console_command("日志 abc").action == "logs"
    assert parse_console_command("最近").action == "recent"


def test_parse_technical_advisor_run_question():
    run_id, question = parse_run_question("abc-123 应该用 FastAPI 还是 Spring Boot？")

    assert run_id == "abc-123"
    assert question == "应该用 FastAPI 还是 Spring Boot？"


def test_validate_run_id_rejects_placeholder_examples_before_api_call():
    assert validate_run_id_for_command("<run_id>") == "请把 `<run_id>` 替换成真实任务 ID。可以输入 `最近` 查看最近任务。"
    assert validate_run_id_for_command("{run_id}") == "请把 `<run_id>` 替换成真实任务 ID。可以输入 `最近` 查看最近任务。"
    assert validate_run_id_for_command("run_id") == "请把 `<run_id>` 替换成真实任务 ID。可以输入 `最近` 查看最近任务。"
    assert validate_run_id_for_command("你的run_id") == "请把 `<run_id>` 替换成真实任务 ID。可以输入 `最近` 查看最近任务。"
    assert validate_run_id_for_command("<abc>") == "run_id 里不能包含尖括号。请使用真实任务 ID，例如 `15676561-612f-48ce-8ff4-e3ca14d9e0c2`。"
    assert validate_run_id_for_command("15676561-612f-48ce-8ff4-e3ca14d9e0c2") is None


def test_recent_runs_format_tells_user_tasks_are_clickable():
    payload = {
        "runs": [
            {
                "id": "15676561-612f-48ce-8ff4-e3ca14d9e0c2",
                "status": "technical_review",
                "requirement": "做一个点餐系统",
            }
        ]
    }

    text = format_recent_runs(payload)

    assert "点击下方任务按钮可以切换当前任务" in text
    assert "做一个点餐系统" in text


def test_format_summary_shows_each_codex_worker_progress():
    from app.chainlit_console import format_summary

    text = format_summary(
        {
            "run": {
                "id": "15676561-612f-48ce-8ff4-e3ca14d9e0c2",
                "status": "worker_executing",
            },
            "status_label": "Codex 执行中",
            "changed_files": [],
            "gate_summary": {"passed": 0, "total": 0},
            "worker_tasks": [
                {
                    "codex_label": "Codex #1",
                    "role": "data_worker",
                    "status": "succeeded",
                    "status_label": "已完成",
                    "thread_id": "thread-1",
                    "execution_snapshot": {"latest_event": "turn.completed"},
                },
                {
                    "codex_label": "Codex #2",
                    "role": "backend_worker",
                    "status": "running",
                    "status_label": "正在执行",
                    "thread_id": "thread-2",
                    "execution_snapshot": {"latest_event": "turn.started"},
                },
            ],
        }
    )

    assert "Codex 执行：" in text
    assert "- Codex #1 `data_worker`：已完成，Thread：`thread-1`" in text
    assert "- Codex #2 `backend_worker`：正在执行，Thread：`thread-2`" in text
    assert "最近事件：turn.started" in text


def test_format_summary_adds_approval_guidance_and_log_navigation():
    from app.chainlit_console import format_summary

    text = format_summary(
        {
            "run": {
                "id": "15676561-612f-48ce-8ff4-e3ca14d9e0c2",
                "status": "technical_review",
                "requirement": "做一个点餐系统",
            },
            "status_label": "等待确认技术方案",
            "changed_files": [],
            "gate_summary": {"passed": 0, "failed": 0, "total": 0},
            "trace": {
                "run_id": "15676561-612f-48ce-8ff4-e3ca14d9e0c2",
                "temporal_workflow_id": "sdlc-15676561-612f-48ce-8ff4-e3ca14d9e0c2",
                "thread_id": "thread-main",
            },
            "codex": {
                "session": {
                    "thread_id": "thread-main",
                }
            },
            "worker_tasks": [],
        }
    )

    assert "下一步建议：" in text
    assert "可直接输入：`批准技术`" in text
    assert "日志导航：" in text
    assert "Temporal Workflow：`sdlc-15676561-612f-48ce-8ff4-e3ca14d9e0c2`" in text
    assert "Codex Thread：`thread-main`" in text


def test_format_summary_supports_backend_contract_aliases_for_technical_review():
    from app.chainlit_console import format_summary

    text = format_summary(
        {
            "run": {
                "id": "15676561-612f-48ce-8ff4-e3ca14d9e0c2",
                "status": "technical-review-pending",
                "requirement": "做一个点餐系统",
            },
            "statusLabel": "等待确认技术方案",
            "changedFiles": ["app/ui/app.js"],
            "gateSummary": {"passed": 1, "failed": 0, "total": 1},
            "trace": {
                "runId": "15676561-612f-48ce-8ff4-e3ca14d9e0c2",
                "temporalWorkflowId": "sdlc-15676561-612f-48ce-8ff4-e3ca14d9e0c2",
                "threadId": "thread-trace",
            },
            "codex": {
                "session": {
                    "threadId": "thread-main",
                }
            },
            "documents": {
                "technicalDecisions": "# Technical Decisions\n\n继续使用 FastAPI。",
            },
            "workerTasks": [
                {
                    "codexLabel": "Codex #2",
                    "role": "frontend_worker",
                    "status": "running",
                    "statusLabel": "正在执行",
                    "threadId": "worker-thread-2",
                    "executionSnapshot": {"latestEvent": "rendering overview"},
                }
            ],
        }
    )

    assert "状态：等待确认技术方案" in text
    assert "改动文件：app/ui/app.js" in text
    assert "当前焦点：" in text
    assert "技术方案" in text
    assert "推荐命令：" in text
    assert "`批准技术`" in text
    assert "- Codex #2 `frontend_worker`：正在执行，Thread：`worker-thread-2`" in text
    assert "最近事件：rendering overview" in text
    assert "Temporal Workflow：`sdlc-15676561-612f-48ce-8ff4-e3ca14d9e0c2`" in text
    assert "Codex Thread：`thread-main`" in text


def test_format_summary_adds_failure_triage_guidance():
    from app.chainlit_console import format_summary

    text = format_summary(
        {
            "run": {
                "id": "15676561-612f-48ce-8ff4-e3ca14d9e0c2",
                "status": "failed",
                "requirement": "做一个点餐系统",
            },
            "status_label": "失败",
            "changed_files": ["app/ui/app.js"],
            "gate_summary": {"passed": 0, "failed": 1, "total": 1},
            "trace": {
                "run_id": "15676561-612f-48ce-8ff4-e3ca14d9e0c2",
                "temporal_workflow_id": "sdlc-15676561-612f-48ce-8ff4-e3ca14d9e0c2",
                "thread_id": "thread-main",
            },
            "codex": {
                "session": {
                    "thread_id": "thread-main",
                }
            },
            "worker_tasks": [
                {
                    "codex_label": "Codex #1",
                    "role": "frontend_worker",
                    "status": "failed",
                    "status_label": "失败",
                    "thread_id": "worker-thread-1",
                    "execution_snapshot": {"latest_event": "pytest failed"},
                }
            ],
        }
    )

    assert "失败排查：" in text
    assert "优先输入 `日志` 查看 Codex stderr / JSONL" in text
    assert "- Codex #1 `frontend_worker`：失败，Thread：`worker-thread-1`" in text
    assert "最近事件：pytest failed" in text


def test_format_summary_highlights_focus_document_and_command_shortcuts():
    from app.chainlit_console import format_summary

    text = format_summary(
        {
            "run": {
                "id": "15676561-612f-48ce-8ff4-e3ca14d9e0c2",
                "status": "technical_review",
                "requirement": "做一个点餐系统",
            },
            "status_label": "等待确认技术方案",
            "changed_files": [],
            "gate_summary": {"passed": 0, "failed": 0, "total": 0},
            "documents": {
                "technical_decisions": "# Technical Decisions\n\n推荐继续使用 FastAPI。",
            },
            "worker_tasks": [],
        }
    )

    assert "当前焦点：" in text
    assert "技术方案" in text
    assert "推荐命令：" in text
    assert "`批准技术`" in text
    assert "`技术顾问 <你的问题>`" in text


def test_summary_action_specs_prioritize_current_approval_stage():
    technical_actions = build_summary_action_specs(
        {
            "run": {
                "status": "technical_review",
            }
        }
    )
    spec_actions = build_summary_action_specs(
        {
            "run": {
                "status": "spec_waiting",
            }
        }
    )

    assert [action["name"] for action in technical_actions[:3]] == [
        "show_technical_decisions",
        "approve_technical",
        "ask_technical_advisor",
    ]
    assert [action["name"] for action in spec_actions[:3]] == [
        "show_spec_document",
        "approve_spec",
        "show_logs",
    ]
    assert any(action["name"] == "show_logs" for action in technical_actions)


def test_summary_action_specs_prioritize_deployment_approval_stage():
    deploy_actions = build_summary_action_specs(
        {
            "run": {
                "status": "deploy_waiting",
            }
        }
    )

    assert [action["name"] for action in deploy_actions[:3]] == [
        "approve_deploy",
        "show_acceptance_report",
        "show_logs",
    ]


def test_summary_action_specs_accept_backend_status_aliases():
    technical_actions = build_summary_action_specs(
        {
            "run": {
                "status": "technical-review-pending",
            }
        }
    )
    spec_actions = build_summary_action_specs(
        {
            "run": {
                "status": "spec-review-pending",
            }
        }
    )

    assert [action["name"] for action in technical_actions[:3]] == [
        "show_technical_decisions",
        "approve_technical",
        "ask_technical_advisor",
    ]
    assert [action["name"] for action in spec_actions[:3]] == [
        "show_spec_document",
        "approve_spec",
        "show_logs",
    ]


def test_summary_action_specs_prioritize_triage_actions_for_failed_runs():
    failed_actions = build_summary_action_specs(
        {
            "run": {
                "status": "failed",
            }
        }
    )

    assert [action["name"] for action in failed_actions[:3]] == [
        "show_logs",
        "show_worker_progress",
        "show_failure_help",
    ]


def test_recent_run_action_specs_are_clickable_task_choices():
    payload = {
        "runs": [
            {
                "id": "15676561-612f-48ce-8ff4-e3ca14d9e0c2",
                "status": "technical_review",
                "requirement": "做一个点餐系统",
            }
        ]
    }

    actions = build_recent_run_action_specs(payload)

    assert actions == [
        {
            "name": "select_run",
            "label": "做一个点餐系统",
            "tooltip": "切换到 technical_review · 15676561",
            "icon": "history",
            "payload": {"run_id": "15676561-612f-48ce-8ff4-e3ca14d9e0c2"},
        }
    ]


def test_current_task_action_specs_include_clickable_commands():
    actions = build_current_task_action_specs(has_active_run=True)

    assert [action["name"] for action in actions] == [
        "show_recent_runs",
        "show_status",
        "ask_technical_advisor",
        "approve_technical",
        "approve_spec",
        "approve_deploy",
        "show_logs",
    ]
    assert [action["label"] for action in actions] == [
        "最近任务",
        "状态",
        "技术顾问",
        "批准技术",
        "批准 Spec",
        "批准部署",
        "日志",
    ]


def test_starter_specs_expose_native_bottom_bar_commands():
    starters = build_starter_specs()

    assert [starter["label"] for starter in starters] == [
        "最近任务",
        "当前状态",
        "查看日志",
        "问技术顾问",
        "批准技术",
        "批准 Spec",
    ]
    assert [starter["message"] for starter in starters] == [
        "最近",
        "状态",
        "日志",
        "技术顾问 后端用 FastAPI 还是 Spring Boot？",
        "批准技术",
        "批准",
    ]


def test_resolve_run_id_can_use_current_page_task():
    run_id, error = resolve_run_id_for_command("", "15676561-612f-48ce-8ff4-e3ca14d9e0c2")

    assert run_id == "15676561-612f-48ce-8ff4-e3ca14d9e0c2"
    assert error is None


def test_resolve_run_id_requires_current_page_task_or_argument():
    run_id, error = resolve_run_id_for_command("", None)

    assert run_id == ""
    assert error == "当前页面还没有绑定任务。请先创建任务，或输入 `最近` 选择一个任务。"


def test_resolve_technical_advisor_can_use_current_page_task():
    run_id, question, error = resolve_technical_advisor_request(
        "后端用 FastAPI 还是 Spring Boot？",
        "15676561-612f-48ce-8ff4-e3ca14d9e0c2",
    )

    assert run_id == "15676561-612f-48ce-8ff4-e3ca14d9e0c2"
    assert question == "后端用 FastAPI 还是 Spring Boot？"
    assert error is None


def test_resolve_technical_advisor_still_accepts_explicit_run_id():
    run_id, question, error = resolve_technical_advisor_request(
        "15676561-612f-48ce-8ff4-e3ca14d9e0c2 后端用 FastAPI 还是 Spring Boot？",
        "aaaaaaaa-1111-2222-3333-bbbbbbbbbbbb",
    )

    assert run_id == "15676561-612f-48ce-8ff4-e3ca14d9e0c2"
    assert question == "后端用 FastAPI 还是 Spring Boot？"
    assert error is None


def test_technical_advisor_builds_codex_prompt_with_task_boundary(tmp_path):
    summary = {
        "run": {
            "id": "run-1",
            "requirement": "做一个点餐系统",
            "status": "technical_review",
        },
        "documents": {
            "technical_decisions": "# Technical Decisions\n\n推荐 Spring Boot。",
        },
    }

    prompt = TechnicalAdvisorConsultant(project_root=tmp_path).build_prompt(
        summary=summary,
        user_question="后端是否应该换成 FastAPI？",
    )

    assert "你是 Agentic SDLC 的 Codex 技术顾问智能体" in prompt
    assert "只讨论技术方案，不写业务代码" in prompt
    assert "做一个点餐系统" in prompt
    assert "推荐 Spring Boot" in prompt
    assert "后端是否应该换成 FastAPI？" in prompt
    assert "最终建议" in prompt


def test_question_marks_show_help_instead_of_creating_short_task():
    for text in ["?", "??", "？", "？？"]:
        assert parse_console_command(text).action == "help"


def test_short_create_requirement_is_rejected_before_api_call():
    assert validate_requirement_text("??") == "请写清楚任务需求，至少 3 个字符。输入 `帮助` 可以查看命令。"
    assert validate_requirement_text("给 README.md 增加说明") is None


def test_requirement_consultant_builds_codex_prompt_with_history(tmp_path):
    draft = RequirementDraft(
        user_messages=["我想做一个库存系统"],
        consultant_messages=["建议先确认角色权限。"],
    )

    prompt = RequirementConsultant(project_root=tmp_path).build_prompt(
        draft=draft,
        user_message="需要网页登录和报表",
    )

    assert "你是 Agentic SDLC 的中文需求确认智能体" in prompt
    assert "我想做一个库存系统" in prompt
    assert "建议先确认角色权限。" in prompt
    assert "需要网页登录和报表" in prompt
    assert "不要创建任务" in prompt
    assert "回复“创建这个任务”" in prompt


def test_requirement_consultant_records_codex_advice_without_starting_platform_run(tmp_path):
    class FakeRunner:
        def __init__(self):
            self.request = None

        def run(self, request):
            self.request = request
            request.output_last_message_path.write_text(
                "## 需求草稿\n做一个库存系统。\n\n## 需要你确认的问题\n- 是否需要登录？\n",
                encoding="utf-8",
            )
            request.json_log_path.write_text('{"type":"thread.started","thread_id":"thread-1"}\n', encoding="utf-8")
            request.stderr_path.write_text("", encoding="utf-8")

            class Result:
                exit_code = 0

            return Result()

    fake = FakeRunner()
    consultant = RequirementConsultant(
        project_root=tmp_path,
        artifacts_root=tmp_path / "artifacts",
        runner=fake,
    )

    response = consultant.consult(
        draft=RequirementDraft(),
        user_message="我想做库存系统",
    )

    assert response.advice.startswith("## 需求草稿")
    assert response.thread_id == "thread-1"
    assert response.output_path.exists()
    assert fake.request is not None
    assert fake.request.cwd == tmp_path


def test_requirement_draft_round_trips_through_thread_metadata():
    original = RequirementDraft(
        user_messages=["做一个点餐系统"],
        consultant_messages=["## 需求草稿\n点餐系统。"],
        thread_id="codex-thread-1",
    )

    restored = requirement_draft_from_thread(
        {"metadata": {"requirement_draft": requirement_draft_to_metadata(original)}}
    )

    assert restored.user_messages == ["做一个点餐系统"]
    assert restored.consultant_messages == ["## 需求草稿\n点餐系统。"]
    assert restored.thread_id == "codex-thread-1"


def test_console_session_state_round_trips_full_metadata():
    original = ConsoleSessionState(
        requirement_draft=RequirementDraft(
            user_messages=["做一个点餐系统"],
            consultant_messages=["## 需求草稿\n点餐系统。"],
            thread_id="codex-thread-1",
        ),
        technical_advisor_threads={"run-1": "tech-thread-1"},
        active_run_id="run-1",
    )

    restored = ConsoleSessionState.from_thread({"metadata": original.metadata()})

    assert restored.active_run_id == "run-1"
    assert restored.technical_advisor_threads == {"run-1": "tech-thread-1"}
    assert restored.requirement_draft.user_messages == ["做一个点餐系统"]


def test_requirement_draft_can_restore_legacy_chainlit_history_steps():
    thread = {
        "metadata": {},
        "steps": [
            {"type": "user_message", "output": "完成一个html网页点餐系统。", "createdAt": "1"},
            {"type": "assistant_message", "output": "正在调用 Codex 需求顾问分析你的想法...", "createdAt": "2"},
            {
                "type": "assistant_message",
                "output": (
                    "## 需求草稿\n点餐系统。\n\n"
                    "---\n"
                    "需求顾问 Thread ID：`019e2c3f-4b26-7740-8164-8a151392bea0`\n\n"
                    "如果你确认这个方向，回复：`创建这个任务`。"
                ),
                "createdAt": "3",
            },
            {"type": "user_message", "output": "建议怎么优化？", "createdAt": "4"},
            {"type": "assistant_message", "output": "正在调用 Codex 需求顾问分析你的想法...", "createdAt": "5"},
            {
                "type": "assistant_message",
                "output": (
                    "需求顾问调用失败，exit_code=1。\n\n"
                    "Error: timed out waiting for cloud requirements after 15s\n\n"
                    "---\n"
                    "需求顾问 Thread ID：`-`"
                ),
                "createdAt": "6",
            },
        ],
    }

    restored = requirement_draft_from_thread(thread)

    assert restored.user_messages == ["完成一个html网页点餐系统。"]
    assert restored.consultant_messages == ["## 需求草稿\n点餐系统。"]
    assert restored.thread_id == "019e2c3f-4b26-7740-8164-8a151392bea0"


def test_build_confirmed_requirement_uses_latest_codex_draft():
    draft = RequirementDraft(
        user_messages=["我想做库存系统"],
        consultant_messages=["## 需求草稿\n做一个库存系统。\n\n## 建议技术方向\nVue + FastAPI"],
    )

    requirement = build_confirmed_requirement(draft)

    assert "## 用户原始需求" in requirement
    assert "我想做库存系统" in requirement
    assert "## Codex 需求顾问确认稿" in requirement
    assert "Vue + FastAPI" in requirement
