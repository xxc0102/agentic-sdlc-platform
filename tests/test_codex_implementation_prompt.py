from __future__ import annotations

from app.workflows.activities import build_implementation_prompt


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
