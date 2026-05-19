from __future__ import annotations

from pathlib import Path

from app.runners.codex_log_parser import build_codex_timeline, extract_changed_files, extract_thread_id


def test_build_codex_timeline_turns_jsonl_events_into_readable_items():
    events = [
        {
            "type": "item.completed",
            "item": {
                "type": "agent_message",
                "text": "我先检查后端认证逻辑。",
            },
        },
        {
            "type": "item.completed",
            "item": {
                "type": "command_execution",
                "command": "/bin/bash -lc 'mvn -q test'",
                "aggregated_output": "BUILD SUCCESS",
                "exit_code": 0,
                "status": "completed",
            },
        },
        {
            "type": "item.completed",
            "item": {
                "type": "file_change",
                "changes": [
                    {"path": "/repo/backend/AuthInterceptor.java", "kind": "update"},
                    {"path": "/repo/frontend/App.vue", "kind": "add"},
                ],
                "status": "completed",
            },
        },
    ]

    timeline = build_codex_timeline(events, output="最终回答", stderr="")

    assert timeline == [
        {
            "kind": "agent_message",
            "title": "Codex",
            "body": "我先检查后端认证逻辑。",
            "meta": "",
        },
        {
            "kind": "command",
            "title": "执行命令",
            "body": "/bin/bash -lc 'mvn -q test'\n\nBUILD SUCCESS",
            "meta": "exit_code=0 · completed",
        },
        {
            "kind": "file_change",
            "title": "文件变更",
            "body": "- update backend/AuthInterceptor.java\n- add frontend/App.vue",
            "meta": "completed",
        },
        {
            "kind": "final_answer",
            "title": "最终回答",
            "body": "最终回答",
            "meta": "",
        },
    ]


def test_build_codex_timeline_includes_stderr_and_ignores_empty_events():
    timeline = build_codex_timeline(
        [{"type": "item.completed", "item": {"type": "agent_message", "text": ""}}],
        output="",
        stderr="warning line",
    )

    assert timeline == [
        {
            "kind": "stderr",
            "title": "STDERR",
            "body": "warning line",
            "meta": "",
        }
    ]


def test_extract_thread_id_from_codex_jsonl_events():
    events = [
        {"type": "turn.started"},
        {"type": "thread.started", "thread_id": "019e1f6c-ecde-7372-8309-70cf02cc8f4a"},
        {"type": "turn.completed"},
    ]

    assert extract_thread_id(events) == "019e1f6c-ecde-7372-8309-70cf02cc8f4a"


def test_extract_thread_id_falls_back_to_session_meta_payload():
    events = [
        {
            "type": "session_meta",
            "payload": {"id": "019e1c06-777f-70e1-9f7e-178566ee4480"},
        }
    ]

    assert extract_thread_id(events) == "019e1c06-777f-70e1-9f7e-178566ee4480"


def test_extract_changed_files_from_codex_file_change_events():
    worktree = Path("/repo/worktree")
    events = [
        {
            "type": "item.completed",
            "item": {
                "type": "file_change",
                "changes": [
                    {"path": "/repo/worktree/README.md", "kind": "update"},
                    {"path": "/repo/worktree/backend/App.java", "kind": "add"},
                    {"path": "/other/project/ignored.txt", "kind": "update"},
                ],
            },
        },
        {
            "type": "item.completed",
            "item": {
                "type": "file_change",
                "changes": [
                    {"path": "/repo/worktree/README.md", "kind": "update"},
                ],
            },
        },
    ]

    assert extract_changed_files(events, worktree) == ["README.md", "backend/App.java"]
