from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class WorkflowStepDescription:
    description: str
    executor: str
    is_codex_step: bool = False


_DEFAULT_DESCRIPTION = WorkflowStepDescription(
    description="平台记录的工作流步骤，当前没有更细的内置说明。",
    executor="平台",
)


_STEP_DESCRIPTIONS: dict[str, WorkflowStepDescription] = {
    "intake": WorkflowStepDescription(
        description="接收任务请求，创建运行记录，保存需求、项目路径和初始状态。",
        executor="平台",
    ),
    "technical_decisions_generation": WorkflowStepDescription(
        description="生成技术确认方案，列出多租户、登录权限、前端、后端、数据库和 Docker 默认选择。",
        executor="技术确认 Codex",
        is_codex_step=True,
    ),
    "technical_review": WorkflowStepDescription(
        description="等待你确认技术方案；批准后才会继续生成 Spec 和执行开发任务。",
        executor="人工确认",
    ),
    "technical_approved": WorkflowStepDescription(
        description="记录技术方案已被批准，工作流可以继续进入 Spec 阶段。",
        executor="人工确认",
    ),
    "technical_rejected": WorkflowStepDescription(
        description="记录技术方案被驳回，工作流会根据反馈重新生成技术方案。",
        executor="人工确认",
    ),
    "spec_generation": WorkflowStepDescription(
        description="根据原始需求生成可人工确认的 Spec 文档，并保存到 artifacts 目录。",
        executor="平台",
    ),
    "spec_waiting": WorkflowStepDescription(
        description="等待你在控制台批准或驳回 Spec；批准后才会进入计划和实现阶段。",
        executor="人工确认",
    ),
    "approved": WorkflowStepDescription(
        description="记录 Spec 已被批准，工作流可以继续执行后续阶段。",
        executor="人工确认",
    ),
    "planning": WorkflowStepDescription(
        description="把任务切换到规划阶段，准备生成实现计划。",
        executor="平台",
    ),
    "plan_generation": WorkflowStepDescription(
        description="生成实现计划文档，说明后续如何准备 worktree、执行 Codex 和运行检查。",
        executor="平台",
    ),
    "worker_plan_generation": WorkflowStepDescription(
        description="Manager Agent 根据需求、技术方案、Spec 和计划拆分多个 Codex worker，保存角色、目标、允许路径和依赖关系。",
        executor="Manager Agent",
        is_codex_step=True,
    ),
    "prepare_worktree": WorkflowStepDescription(
        description="为目标项目创建独立 Git worktree 和分支，让 Codex 的改动不会直接污染原项目。",
        executor="平台",
    ),
    "implementation": WorkflowStepDescription(
        description="调用 codex exec 在隔离 worktree 中完成代码实现，并记录输出、日志和改动文件。",
        executor="Codex exec",
        is_codex_step=True,
    ),
    "worker_implementation": WorkflowStepDescription(
        description="按 Manager 计划分阶段执行多个 Codex worker；同一依赖层并行执行，并把每个 worker 的 thread_id 和结果写回数据库。",
        executor="多个 Codex worker",
        is_codex_step=True,
    ),
    "run_codex_implementation": WorkflowStepDescription(
        description="调用 codex exec 在隔离 worktree 中完成代码实现，并记录输出、日志和改动文件。",
        executor="Codex exec",
        is_codex_step=True,
    ),
    "build_gate": WorkflowStepDescription(
        description="执行构建检查 gate，记录构建命令、结果和日志路径。",
        executor="Gate",
    ),
    "test_gate": WorkflowStepDescription(
        description="执行测试检查 gate，记录测试命令、结果和日志路径。",
        executor="Gate",
    ),
    "review_gate": WorkflowStepDescription(
        description="执行评审 gate，生成 review 证据，后续可接入 PR-Agent 或更严格的审查。",
        executor="Gate",
    ),
    "deploy_gate": WorkflowStepDescription(
        description="执行部署检查；部署关闭时记录 no-op，部署开启并批准后执行远程部署命令。",
        executor="Gate",
    ),
    "deployment_plan": WorkflowStepDescription(
        description="生成部署计划，写明目标服务器、远程目录、固定部署命令和审批要求。",
        executor="平台",
    ),
    "deploy_waiting": WorkflowStepDescription(
        description="等待你批准或拒绝真实部署；未批准前不会连接服务器。",
        executor="人工确认",
    ),
    "deploy_approved": WorkflowStepDescription(
        description="记录部署已被批准，工作流可以继续执行远程部署 activity。",
        executor="人工确认",
    ),
    "deploy_rejected": WorkflowStepDescription(
        description="记录部署被拒绝，工作流停止远程部署。",
        executor="人工确认",
    ),
    "pr_review_draft": WorkflowStepDescription(
        description="根据改动文件和 gate 结果生成 PR 审查草稿，方便后续推到 Gitea 后审查。",
        executor="平台",
    ),
    "acceptance_gate": WorkflowStepDescription(
        description="执行产品验收检查，确认需求里的关键交付物真实存在并已接入。",
        executor="平台",
    ),
    "acceptance_report": WorkflowStepDescription(
        description="生成最终验收报告，汇总需求、分支、worktree、gate 结果和改动文件。",
        executor="平台",
    ),
    "archive": WorkflowStepDescription(
        description="归档本次运行，把任务状态标记为完成。",
        executor="平台",
    ),
    "failed": WorkflowStepDescription(
        description="工作流发生错误，记录失败原因，等待你查看日志后决定是否重试或返工。",
        executor="平台",
    ),
    "cancelled": WorkflowStepDescription(
        description="任务被取消，工作流停止继续执行。",
        executor="平台",
    ),
}


_STEP_ACTIVITY_TYPES: dict[str, tuple[str, ...]] = {
    "intake": ("create_run_record",),
    "technical_decisions_generation": ("generate_technical_decisions",),
    "technical_review": ("mark_run_status",),
    "technical_approved": ("mark_run_status",),
    "technical_rejected": ("mark_run_status",),
    "spec_generation": ("generate_spec",),
    "spec_waiting": ("mark_run_status",),
    "approved": ("mark_run_status",),
    "planning": ("mark_run_status",),
    "plan_generation": ("generate_plan",),
    "worker_plan_generation": ("generate_worker_plan",),
    "prepare_worktree": ("prepare_worktree",),
    "implementation": ("run_codex_implementation",),
    "worker_implementation": (
        "run_codex_worker_task",
        "finalize_codex_worker_tasks",
        "run_codex_worker_tasks",
    ),
    "run_codex_implementation": ("run_codex_implementation",),
    "build_gate": ("run_build_gate",),
    "test_gate": ("run_test_gate",),
    "review_gate": ("run_review_gate",),
    "acceptance_gate": ("run_acceptance_gate",),
    "deployment_plan": ("generate_deployment_plan",),
    "deploy_waiting": ("mark_run_status",),
    "deploy_approved": ("mark_run_status",),
    "deploy_rejected": ("mark_run_status",),
    "deploy_gate": ("run_deploy_gate",),
    "pr_review_draft": ("generate_pr_review_draft",),
    "acceptance_report": ("generate_acceptance_report",),
    "archive": ("archive_run",),
    "failed": ("mark_run_status",),
    "cancelled": ("mark_run_status",),
}


def describe_workflow_step(name: str) -> WorkflowStepDescription:
    return _STEP_DESCRIPTIONS.get(name, _DEFAULT_DESCRIPTION)


def temporal_activity_types_for_step(name: str) -> tuple[str, ...]:
    return _STEP_ACTIVITY_TYPES.get(name, (name,))
