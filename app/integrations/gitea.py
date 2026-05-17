from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import httpx

from app.core.config import Settings
from app.integrations.pr_review import PullRequestDraft, build_pr_body, build_pr_title


@dataclass(frozen=True)
class GiteaPullRequestPayload:
    title: str
    body: str
    head: str
    base: str


def gitea_is_configured(settings: Settings) -> bool:
    return all(
        [
            settings.gitea_base_url,
            settings.gitea_token,
            settings.gitea_owner,
            settings.gitea_repo,
        ]
    )


def build_gitea_pull_request_payload(
    draft: PullRequestDraft,
    base_branch: str,
) -> GiteaPullRequestPayload:
    return GiteaPullRequestPayload(
        title=build_pr_title(draft),
        body=build_pr_body(draft),
        head=draft.branch_name or "",
        base=base_branch,
    )


async def create_gitea_pull_request(
    settings: Settings,
    payload: GiteaPullRequestPayload,
) -> dict[str, Any]:
    if not gitea_is_configured(settings):
        raise ValueError("Gitea is not configured")
    if not payload.head:
        raise ValueError("Pull request head branch is required")

    api_base = settings.gitea_base_url.rstrip("/")
    url = f"{api_base}/api/v1/repos/{settings.gitea_owner}/{settings.gitea_repo}/pulls"
    async with httpx.AsyncClient(timeout=30) as client:
        response = await client.post(
            url,
            headers={"Authorization": f"token {settings.gitea_token}"},
            json={
                "title": payload.title,
                "body": payload.body,
                "head": payload.head,
                "base": payload.base,
            },
        )
        response.raise_for_status()
        return response.json()
