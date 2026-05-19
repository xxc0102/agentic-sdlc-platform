from __future__ import annotations

from app.workflows.activities import (
    build_implementation_prompt,
    build_worker_continuation_prompt,
    build_worker_execution_prompt,
)


def test_readme_only_requirement_uses_docs_only_prompt():
    prompt = build_implementation_prompt(
        "给 README.md 增加一个真实 Codex 工作台测试章节。只修改 README.md。"
    )

    assert "README.md" in prompt
    assert "Only modify the requested documentation files" in prompt
    assert "Do not run the full test suite" in prompt
    assert "git diff --check" in prompt
    assert "git status --short" in prompt


def test_readme_test_description_is_still_docs_only_prompt():
    prompt = build_implementation_prompt("给 README.md 增加一个项目测试说明章节")

    assert "Only modify the requested documentation files" in prompt
    assert "Do not run the full test suite" in prompt


def test_code_requirement_uses_targeted_test_prompt():
    prompt = build_implementation_prompt("修复 app/api/runs.py 中任务摘要接口的 bug")

    assert "Run targeted local tests" in prompt
    assert "Use short timeouts" in prompt
    assert "Do not run unrelated full-suite checks" in prompt


def test_scope_review_worker_prompt_allows_reading_source_outside_output_paths():
    prompt = build_worker_execution_prompt(
        "实现纯前端生日网页",
        {
            "role": "backend_worker",
            "stage": "scope_review",
            "objective": "审核是否引入业务后端，只输出审查结论。",
            "allowed_paths": ["artifacts/run/reviews/backend/**"],
            "depends_on": ["frontend_worker"],
        },
    )

    assert "Review worker path policy:" in prompt
    assert "You may read implementation and source files outside allowed paths when needed for review." in prompt
    assert "Only modify or write files inside the allowed paths." in prompt
    assert "If you need to write outside allowed paths, stop and explain why in your final answer." in prompt
    assert "If you need a file outside allowed paths, stop" not in prompt


def test_implementation_worker_prompt_keeps_strict_allowed_path_boundary():
    prompt = build_worker_execution_prompt(
        "实现 API",
        {
            "role": "backend_worker",
            "stage": "implementation",
            "objective": "实现 API",
            "allowed_paths": ["app/api/**"],
            "depends_on": [],
        },
    )

    assert "Review worker path policy:" not in prompt
    assert "If you need a file outside allowed paths, stop and explain why in your final answer." in prompt


def test_scope_review_continuation_prompt_preserves_read_only_review_access():
    prompt = build_worker_continuation_prompt(
        "继续审查 projects/birthday-page/**，只更新审查结论。",
        {
            "role": "database_worker",
            "stage": "scope_review",
            "objective": "审核是否引入数据库，只输出审查结论。",
            "allowed_paths": ["artifacts/run/reviews/database/**"],
        },
    )

    assert "Review worker path policy:" in prompt
    assert "You may read implementation and source files outside allowed paths when needed for review." in prompt
    assert "Only modify or write files inside the allowed paths." in prompt
