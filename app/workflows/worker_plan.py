from __future__ import annotations

import json
import re
from typing import Any


WorkerPlan = dict[str, Any]


def _contains_any(text: str, markers: tuple[str, ...]) -> bool:
    return any(marker in text for marker in markers)


def _worker(
    role: str,
    objective: str,
    allowed_paths: list[str],
    depends_on: list[str] | None = None,
    stage: str = "implementation",
) -> dict[str, Any]:
    return {
        "role": role,
        "stage": stage,
        "objective": objective,
        "allowed_paths": allowed_paths,
        "depends_on": depends_on or [],
    }


def build_fallback_worker_plan(requirement: str) -> WorkerPlan:
    normalized = requirement.lower()
    workers: list[dict[str, Any]] = []

    if _contains_any(
        normalized,
        ("frontend", "front-end", "react", "vue", "next", "ui", "页面", "前端", "界面", "控制台"),
    ):
        workers.append(
            _worker(
                "frontend_worker",
                "实现用户可见的前端页面、交互状态和控制台体验。",
                ["app/ui/**", "frontend/**", "web/**", "src/**/*.tsx", "src/**/*.jsx"],
            )
        )

    if _contains_any(
        normalized,
        ("backend", "fastapi", "api", "auth", "login", "权限", "登录", "接口", "后端", "鉴权"),
    ):
        workers.append(
            _worker(
                "backend_worker",
                "实现后端 API、业务编排、鉴权边界和服务端测试。",
                ["app/api/**", "app/core/**", "backend/**", "src/**/*.py", "tests/**"],
            )
        )

    if _contains_any(
        normalized,
        (
            "postgres",
            "postgresql",
            "mysql",
            "sqlite",
            "database",
            "sqlalchemy",
            "alembic",
            "数据库",
            "数据表",
            "迁移",
        ),
    ):
        workers.append(
            _worker(
                "data_worker",
                "设计数据库模型、迁移脚本和数据访问边界。",
                ["app/db/**", "migrations/**", "alembic/**", "sql/**"],
            )
        )

    if _contains_any(
        normalized,
        (
            "docker",
            "compose",
            "deploy",
            "readme",
            ".md",
            "docs",
            "env",
            "部署",
            "文档",
            "说明",
            "一键启动",
        ),
    ):
        workers.append(
            _worker(
                "infra_docs_worker",
                "完善本地启动、环境配置、Docker 编排和项目文档。",
                ["docker-compose.yml", "Dockerfile", ".env.example", "README.md", "docs/**", "scripts/**"],
            )
        )

    if not workers:
        workers.append(
            _worker(
                "implementation_worker",
                "根据需求完成主要代码实现，并保持改动范围可审查。",
                ["**"],
            )
        )

    implementation_roles = [worker["role"] for worker in workers]
    workers.append(
        _worker(
            "integration_review_worker",
            "整合各 worker 的改动，运行检查，指出合并风险和下一步。",
            ["**"],
            depends_on=implementation_roles,
            stage="verification",
        )
    )
    return {
        "manager_summary": "已按前端、后端、数据、基础设施/文档和集成评审拆分 worker 计划。",
        "workers": workers,
    }


def build_worker_execution_layers(workers: list[dict[str, Any]]) -> list[list[str]]:
    all_roles = [str(worker.get("role") or "").strip() for worker in workers]
    if any(not role for role in all_roles):
        raise ValueError("worker role cannot be empty")
    if len(set(all_roles)) != len(all_roles):
        raise ValueError("worker roles must be unique")

    by_role = {role: worker for role, worker in zip(all_roles, workers, strict=True)}
    all_role_set = set(all_roles)
    for role, worker in by_role.items():
        unknown_deps = [dep for dep in _string_list(worker.get("depends_on")) if dep not in all_role_set]
        if unknown_deps:
            raise ValueError(f"worker {role} depends on unknown roles: {', '.join(unknown_deps)}")

    pending = dict(by_role)
    completed: set[str] = set()
    layers: list[list[str]] = []
    while pending:
        ready = [
            role
            for role, worker in pending.items()
            if all(dep in completed for dep in _string_list(worker.get("depends_on")))
        ]
        if not ready:
            raise ValueError("worker dependencies contain a cycle")
        layers.append(ready)
        for role in ready:
            pending.pop(role)
            completed.add(role)
    return layers


def _string_list(value: Any) -> list[str]:
    if not isinstance(value, list):
        return []
    return [str(item).strip() for item in value if str(item).strip()]


def _normalize_worker(raw_worker: dict[str, Any], index: int) -> dict[str, Any]:
    role = str(raw_worker.get("role") or f"worker_{index}").strip()
    objective = str(raw_worker.get("objective") or raw_worker.get("task") or "完成分配的实现任务。").strip()
    allowed_paths = _string_list(raw_worker.get("allowed_paths")) or ["**"]
    depends_on = _string_list(raw_worker.get("depends_on"))
    stage = str(raw_worker.get("stage") or "implementation").strip()
    return _worker(
        role=role,
        objective=objective,
        allowed_paths=allowed_paths,
        depends_on=depends_on,
        stage=stage,
    )


def normalize_worker_plan(raw_plan: dict[str, Any]) -> WorkerPlan:
    raw_workers = raw_plan.get("workers")
    if not isinstance(raw_workers, list) or not raw_workers:
        raise ValueError("worker plan must contain a non-empty workers list")
    workers = [
        _normalize_worker(worker, index)
        for index, worker in enumerate(raw_workers, start=1)
        if isinstance(worker, dict)
    ]
    if not workers:
        raise ValueError("worker plan workers must be objects")
    return {
        "manager_summary": str(raw_plan.get("manager_summary") or "Manager 已生成 worker 计划。").strip(),
        "workers": workers,
    }


def _extract_json_object(text: str) -> str:
    fenced = re.search(r"```(?:json)?\s*([\s\S]*?)\s*```", text, flags=re.IGNORECASE)
    if fenced:
        return fenced.group(1).strip()
    start = text.find("{")
    end = text.rfind("}")
    if start == -1 or end == -1 or end <= start:
        raise ValueError("no JSON object found in worker plan response")
    return text[start : end + 1]


def parse_worker_plan_response(text: str) -> WorkerPlan:
    raw_json = _extract_json_object(text)
    loaded = json.loads(raw_json)
    if not isinstance(loaded, dict):
        raise ValueError("worker plan response must be a JSON object")
    return normalize_worker_plan(loaded)


def build_worker_plan_prompt(payload: dict[str, Any]) -> str:
    requirement = payload["requirement"]
    technical_path = payload.get("technical_decisions_path") or "-"
    spec_path = payload.get("spec_path") or "-"
    plan_path = payload.get("plan_path") or "-"
    return "\n".join(
        [
            "你是 Agentic SDLC 的 Manager Agent，负责把已确认需求拆成多个 Codex worker 的执行计划。",
            "",
            "目标：",
            "- 根据需求、技术方案、Spec 和实现计划拆分 worker。",
            "- 每个 worker 必须有清晰角色、目标、允许修改路径和依赖关系。",
            "- 后续系统会用这些 worker 计划启动多个 codex exec，所以路径范围必须保守。",
            "- 不要直接修改文件，不要创建任务，只输出计划。",
            "",
            "必须只输出一个 JSON 对象，不要 Markdown，不要解释文字。格式：",
            "{",
            '  "manager_summary": "一句中文总结",',
            '  "workers": [',
            "    {",
            '      "role": "frontend_worker",',
            '      "stage": "implementation",',
            '      "objective": "这个 worker 要完成什么",',
            '      "allowed_paths": ["app/ui/**"],',
            '      "depends_on": []',
            "    }",
            "  ]",
            "}",
            "",
            "拆分建议：",
            "- 前端/UI 单独一个 worker。",
            "- 后端/API/权限单独一个 worker。",
            "- 数据库/迁移单独一个 worker。",
            "- Docker、脚本、README、docs 单独一个 worker。",
            "- 最后保留 integration_review_worker，依赖前面的实现 worker，用于整合检查。",
            "",
            "原始需求：",
            requirement,
            "",
            f"技术方案 artifact：{technical_path}",
            f"Spec artifact：{spec_path}",
            f"Plan artifact：{plan_path}",
        ]
    )


def worker_plan_to_markdown(plan: WorkerPlan) -> str:
    lines = [
        "# Worker Plan",
        "",
        "## Manager Summary",
        "",
        str(plan["manager_summary"]),
        "",
        "## Workers",
        "",
    ]
    for index, worker in enumerate(plan["workers"], start=1):
        lines.extend(
            [
                f"### {index}. {worker['role']}",
                "",
                f"- Stage: {worker['stage']}",
                f"- Objective: {worker['objective']}",
                f"- Allowed paths: {', '.join(worker['allowed_paths'])}",
                f"- Depends on: {', '.join(worker['depends_on']) if worker['depends_on'] else '-'}",
                "",
            ]
        )
    return "\n".join(lines)
