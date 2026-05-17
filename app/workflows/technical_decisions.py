from __future__ import annotations


def build_technical_advisor_prompt(requirement: str, feedback: str | None = None) -> str:
    lines = [
        "You are the technical advisor Codex agent for an Agentic SDLC workflow.",
        "",
        "Your job:",
        "- Discuss and decide the technical approach before implementation starts.",
        "- Give a concrete, high-standard but practical technical proposal.",
        "- Explain trade-offs when there are multiple viable choices.",
        "- Ask only the confirmation questions that must be answered before coding.",
        "- Do not write implementation code.",
        "",
        "Original requirement:",
        requirement,
        "",
        "Output requirements:",
        "- 只输出技术方案，不要输出闲聊内容。",
        "- Use Markdown.",
        "- Start with `# Technical Decisions`.",
        "- Include: recommended architecture, frontend stack, backend stack, database, auth/permissions, Docker/startup, testing strategy, risks, and confirmation questions.",
        "- End with a clear approval rule explaining that implementation starts only after the user approves this technical plan.",
        "",
    ]
    if feedback:
        lines.extend(
            [
                "User feedback or question for this revision:",
                feedback,
                "",
            ]
        )
    return "\n".join(lines)


def build_technical_decisions_markdown(requirement: str, feedback: str | None = None) -> str:
    lines = [
        "# Technical Decisions",
        "",
        "## Original Requirement",
        "",
        requirement,
        "",
        "## Recommended Baseline",
        "",
        "| Topic | Recommended Choice | Alternatives | Why |",
        "| --- | --- | --- | --- |",
        "| SaaS 多租户 | 轻量多租户，核心业务表预留 tenant_id / workspace_id | 不需要多租户；强隔离多租户 | 兼顾正式项目扩展性和实现复杂度。 |",
        "| 登录权限 | 登录 + RBAC | 不需要登录；JWT 登录；OIDC / Keycloak | 大多数业务系统需要角色权限，后续可升级企业统一登录。 |",
        "| 前端技术栈 | Vue 3 + Vite + TypeScript | React + Vite；Next.js；纯 HTML | 适合后台、CRM、工具系统，结构清楚，便于维护。 |",
        "| 后端技术栈 | Spring Boot 3 | FastAPI；NestJS；轻量 Node 服务 | 适合正式业务系统、权限、事务和长期维护。 |",
        "| 数据库 | PostgreSQL | MySQL；SQLite | 默认适合正式项目，事务、JSON 和复杂查询能力强。 |",
        "| 启动方式 | 全量 Docker Compose | 本地手动启动；只 Docker 化数据库 | 方便别人拿到项目后稳定复现环境。 |",
        "",
        "## Confirmation Questions",
        "",
        "1. 项目是否需要真正 SaaS 多租户？默认采用轻量多租户预留。",
        "2. 是否需要登录、角色和权限？默认采用登录 + RBAC。",
        "3. 前端是否接受 Vue 3 + Vite + TypeScript？如果是官网或 SEO 产品，可改 Next.js。",
        "4. 后端是否接受 Spring Boot 3？如果是 AI / 自动化工具，可改 FastAPI。",
        "5. 数据库是否接受 PostgreSQL？如果必须兼容既有环境，可改 MySQL。",
        "6. 是否要求 Docker Compose 一键启动？默认要求。",
        "",
        "## Approval Rule",
        "",
        "请确认以上技术方案。批准后平台才会继续生成 Spec、Plan，并调用 Codex 执行代码实现。",
        "",
    ]
    if feedback:
        lines.extend(["## Revision Feedback", "", feedback, ""])
    return "\n".join(lines)
