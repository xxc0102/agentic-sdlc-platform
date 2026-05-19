from __future__ import annotations

from app.workflows.step_catalog import describe_workflow_step


def test_describe_known_workflow_steps_in_chinese():
    spec = describe_workflow_step("spec_generation")
    technical = describe_workflow_step("technical_decisions_generation")
    implementation = describe_workflow_step("implementation")
    temporal_activity = describe_workflow_step("run_codex_implementation")

    assert spec.description == "根据原始需求生成可人工确认的 Spec 文档，并保存到 artifacts 目录。"
    assert spec.executor == "平台"
    assert spec.is_codex_step is False
    assert technical.executor == "技术确认 Codex"
    assert technical.is_codex_step is True
    assert implementation.description == "调用 codex exec 在隔离 worktree 中完成代码实现，并记录输出、日志和改动文件。"
    assert implementation.executor == "Codex exec"
    assert implementation.is_codex_step is True
    assert temporal_activity.description == implementation.description


def test_describe_unknown_workflow_step_has_safe_fallback():
    description = describe_workflow_step("custom_step")

    assert description.description == "平台记录的工作流步骤，当前没有更细的内置说明。"
    assert description.executor == "平台"
    assert description.is_codex_step is False
