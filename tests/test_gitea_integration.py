from __future__ import annotations

from app.core.config import Settings
from app.integrations.gitea import (
    build_gitea_pull_request_payload,
    gitea_is_configured,
)
from app.integrations.pr_review import PullRequestDraft


def test_gitea_configuration_requires_all_required_fields():
    settings = Settings(
        gitea_base_url="http://127.0.0.1:3000",
        gitea_token="token",
        gitea_owner="owner",
        gitea_repo="repo",
    )

    assert gitea_is_configured(settings)


def test_build_gitea_pull_request_payload_uses_pr_draft():
    draft = PullRequestDraft(
        run_id="run-1",
        requirement="修复 API 摘要",
        branch_name="agentic/run-1/api-summary",
        base_ref="main",
        changed_files=["app/api/runs.py"],
        gate_passed_count=4,
        gate_failed_count=0,
    )

    payload = build_gitea_pull_request_payload(draft, base_branch="main")

    assert payload.head == "agentic/run-1/api-summary"
    assert payload.base == "main"
    assert payload.title.startswith("[Agentic SDLC]")
    assert "app/api/runs.py" in payload.body
