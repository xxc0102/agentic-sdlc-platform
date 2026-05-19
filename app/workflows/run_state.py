from __future__ import annotations

TERMINAL_RUN_STATUSES = {
    "completed",
    "failed",
    "cancelled",
    "deploy_rejected",
    "temporal_start_failed",
}


RUN_STATUS_LABELS = {
    "intake": "已接收",
    "technical_review": "等待确认技术方案",
    "technical_approved": "技术方案已批准",
    "technical_rejected": "技术方案已驳回",
    "spec_waiting": "等待确认 Spec",
    "spec_rejected": "Spec 已驳回",
    "approved": "已批准",
    "planning": "规划中",
    "worker_planning": "Worker 分工规划中",
    "worker_executing": "多个 Codex Worker 执行中",
    "implementing": "实现中",
    "building": "构建检查中",
    "testing": "测试中",
    "reviewing": "评审中",
    "deploy_waiting": "等待批准部署",
    "deploy_approved": "部署已批准",
    "deploy_rejected": "部署已拒绝",
    "deploying": "部署检查中",
    "reporting": "生成报告中",
    "completed": "已完成",
    "failed": "失败",
    "cancelled": "已取消",
    "temporal_start_failed": "Temporal 启动失败",
}


WORKER_STATUS_LABELS = {
    "planned": "等待执行",
    "running": "正在执行",
    "succeeded": "已完成",
    "failed": "失败",
    "cancelled": "已取消",
}


def run_status_label(status: str) -> str:
    return RUN_STATUS_LABELS.get(status, status)


def worker_status_label(status: str) -> str:
    return WORKER_STATUS_LABELS.get(status, status)


def is_terminal_run_status(status: str) -> bool:
    return status in TERMINAL_RUN_STATUSES
