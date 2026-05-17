from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class PullRequestDraft:
    run_id: str
    requirement: str
    branch_name: str | None
    base_ref: str
    changed_files: list[str]
    gate_passed_count: int
    gate_failed_count: int


def build_pr_title(draft: PullRequestDraft) -> str:
    short_requirement = draft.requirement.strip().replace("\n", " ")
    if len(short_requirement) > 72:
        short_requirement = short_requirement[:69] + "..."
    return f"[Agentic SDLC] {short_requirement}"


def build_pr_body(draft: PullRequestDraft) -> str:
    changed = "\n".join(f"- `{file}`" for file in draft.changed_files) or "- 暂无"
    return "\n".join(
        [
            "## Summary",
            "",
            f"- Run ID: `{draft.run_id}`",
            f"- Requirement: {draft.requirement}",
            f"- Branch: `{draft.branch_name or '-'}`",
            f"- Gate: {draft.gate_passed_count} passed, {draft.gate_failed_count} failed",
            "",
            "## Changed Files",
            "",
            changed,
            "",
            "## Review Checklist",
            "",
            "- [ ] 检查 worktree diff 是否只包含需求范围内的改动",
            "- [ ] 运行 PR-Agent 审查并处理建议",
            "- [ ] gate 失败数为 0 后再合并",
        ]
    )


def build_pr_review_markdown(draft: PullRequestDraft) -> str:
    recommendation = "建议创建 PR" if draft.gate_failed_count == 0 else "暂不建议创建 PR"
    changed = "\n".join(f"- {file}" for file in draft.changed_files) or "- 暂无"
    return "\n".join(
        [
            "# Gitea Pull Request Draft",
            "",
            f"Run ID: {draft.run_id}",
            f"Base: {draft.base_ref}",
            f"Head: {draft.branch_name or '-'}",
            f"Recommendation: {recommendation}",
            "",
            "## Title",
            "",
            build_pr_title(draft),
            "",
            "## Changed Files",
            "",
            changed,
            "",
            "## Body",
            "",
            build_pr_body(draft),
            "",
            "## PR-Agent",
            "",
            "PR 创建后运行 PR-Agent 审查。建议命令或集成方式：",
            "",
            "```bash",
            "python -m pr_agent.cli --pr_url <gitea-pr-url> review",
            "python -m pr_agent.cli --pr_url <gitea-pr-url> improve",
            "```",
            "",
            "如果配置了 Gitea token，可以把本草案内容作为创建 PR 的 title/body。",
            "",
        ]
    )
