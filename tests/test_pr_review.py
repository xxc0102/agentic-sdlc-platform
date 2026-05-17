from __future__ import annotations

from app.integrations.pr_review import PullRequestDraft, build_pr_review_markdown


def test_pr_review_markdown_contains_gitea_and_pr_agent_next_steps():
    draft = PullRequestDraft(
        run_id="run-1",
        requirement="修复 API 摘要",
        branch_name="agentic/run-1/api-summary",
        base_ref="main",
        changed_files=["app/api/runs.py", "tests/test_console_api.py"],
        gate_passed_count=4,
        gate_failed_count=0,
    )

    markdown = build_pr_review_markdown(draft)

    assert "Gitea Pull Request Draft" in markdown
    assert "agentic/run-1/api-summary" in markdown
    assert "app/api/runs.py" in markdown
    assert "tests/test_console_api.py" in markdown
    assert "建议创建 PR" in markdown
    assert "PR-Agent" in markdown
