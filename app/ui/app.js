const state = {
  selectedRunId: null,
  stream: null,
  terminal: null,
  terminalText: "",
  runStatuses: {},
};

const $ = (id) => document.getElementById(id);

const pick = (value, ...keys) => {
  if (!value || typeof value !== "object") return undefined;
  for (const key of keys) {
    if (value[key] !== undefined && value[key] !== null) {
      return value[key];
    }
  }
  return undefined;
};

const normalizeKey = (value) =>
  String(value ?? "")
    .replace(/([a-z0-9])([A-Z])/g, "$1_$2")
    .replace(/[\s-]+/g, "_")
    .replace(/^_+|_+$/g, "")
    .toLowerCase()
    .replace(/_+/g, "_");

const normalizeRunStatus = (value) => {
  const status = normalizeKey(value);
  if (!status) return "";
  if (status === "temporal_start_failed") return status;
  if (status.startsWith("technical_review") || (status.includes("technical") && status.includes("review"))) {
    return "technical_review";
  }
  if (status.startsWith("spec_review") || status.startsWith("spec_wait") || ["spec_pending", "spec"].includes(status)) {
    return "spec_waiting";
  }
  if (
    status.startsWith("worker_execut") ||
    ["implementation_running", "execution_running", "running", "in_progress", "executing"].includes(status)
  ) {
    return "worker_executing";
  }
  if (status.includes("cancel")) return "cancelled";
  if (status.includes("fail") || ["error", "errored"].includes(status)) return "failed";
  if (["completed", "complete", "done", "succeeded", "success"].includes(status)) return "completed";
  return status;
};

const normalizeWorkerStatus = (value) => {
  const status = normalizeKey(value);
  if (!status) return "";
  if (status.includes("cancel")) return "cancelled";
  if (status.includes("fail") || ["error", "errored"].includes(status)) return "failed";
  if (["running", "in_progress", "executing"].includes(status)) return "running";
  if (["planned", "pending"].includes(status)) return "planned";
  if (["completed", "complete", "done"].includes(status)) return "completed";
  if (["succeeded", "success"].includes(status)) return "succeeded";
  return status;
};

const normalizeGateSummary = (gateSummary) => ({
  passed: Number(pick(gateSummary, "passed") || 0),
  failed: Number(pick(gateSummary, "failed") || 0),
  total: Number(pick(gateSummary, "total") || 0),
});

const normalizeExecutionSnapshot = (snapshot) => ({
  latest_event: pick(snapshot, "latest_event", "latestEvent") || "",
  output_excerpt: pick(snapshot, "output_excerpt", "outputExcerpt") || "",
  event_count: Number(pick(snapshot, "event_count", "eventCount") || 0),
});

const normalizeExecutionPaths = (paths) => ({
  worker_dir: pick(paths, "worker_dir", "workerDir") || "",
  prompt: pick(paths, "prompt") || "",
  events: pick(paths, "events") || "",
  output: pick(paths, "output") || "",
  stderr: pick(paths, "stderr") || "",
  session: pick(paths, "session") || "",
});

const normalizeWorkerTask = (task) => ({
  ...task,
  id: pick(task, "id") || "",
  sequence: pick(task, "sequence"),
  role: pick(task, "role") || "",
  objective: pick(task, "objective") || "",
  stage: pick(task, "stage") || "",
  status: normalizeWorkerStatus(pick(task, "status")),
  status_label: pick(task, "status_label", "statusLabel") || "",
  thread_id: pick(task, "thread_id", "threadId") || "",
  codex_label: pick(task, "codex_label", "codexLabel") || "",
  last_summary: pick(task, "last_summary", "lastSummary") || "",
  depends_on: Array.isArray(pick(task, "depends_on", "dependsOn")) ? pick(task, "depends_on", "dependsOn") : [],
  allowed_paths: Array.isArray(pick(task, "allowed_paths", "allowedPaths"))
    ? pick(task, "allowed_paths", "allowedPaths")
    : [],
  changed_files: Array.isArray(pick(task, "changed_files", "changedFiles"))
    ? pick(task, "changed_files", "changedFiles")
    : [],
  execution_snapshot: normalizeExecutionSnapshot(pick(task, "execution_snapshot", "executionSnapshot") || {}),
  execution_paths: normalizeExecutionPaths(pick(task, "execution_paths", "executionPaths") || {}),
});

const normalizeRun = (run) => ({
  ...run,
  id: pick(run, "id", "run_id", "runId") || "",
  status: normalizeRunStatus(pick(run, "status", "phase", "state")),
  status_label: pick(run, "status_label", "statusLabel") || "",
  requirement: pick(run, "requirement", "title", "name") || "",
  temporal_workflow_id: pick(run, "temporal_workflow_id", "temporalWorkflowId", "workflow_id", "workflowId") || "",
  worker_tasks: Array.isArray(pick(run, "worker_tasks", "workerTasks"))
    ? pick(run, "worker_tasks", "workerTasks").map(normalizeWorkerTask)
    : [],
  steps: Array.isArray(pick(run, "steps")) ? pick(run, "steps") : [],
  gate_results: Array.isArray(pick(run, "gate_results", "gateResults")) ? pick(run, "gate_results", "gateResults") : [],
});

const normalizeDocuments = (documents) => ({
  technical_decisions:
    pick(documents, "technical_decisions", "technicalDecisions", "technical_decision", "technicalDecision") || "",
  spec: pick(documents, "spec", "spec_markdown", "specMarkdown") || "",
  acceptance_report: pick(documents, "acceptance_report", "acceptanceReport") || "",
  worker_plan: pick(documents, "worker_plan", "workerPlan") || "",
  plan: pick(documents, "plan") || "",
  review: pick(documents, "review") || "",
});

const normalizeTrace = (trace) => ({
  run_id: pick(trace, "run_id", "runId") || "",
  temporal_workflow_id: pick(trace, "temporal_workflow_id", "temporalWorkflowId", "workflow_id", "workflowId") || "",
  thread_id: pick(trace, "thread_id", "threadId") || "",
});

const normalizePaths = (paths) => ({
  project_path: pick(paths, "project_path", "projectPath") || "",
  worktree_path: pick(paths, "worktree_path", "worktreePath") || "",
  artifacts_dir: pick(paths, "artifacts_dir", "artifactsDir") || "",
});

const normalizeRuntime = (runtime) => ({
  codex_dry_run: Boolean(pick(runtime, "codex_dry_run", "codexDryRun")),
  codex_provider: pick(runtime, "codex_provider", "codexProvider") || "",
  codex_mode: pick(runtime, "codex_mode", "codexMode") || "",
  codex_model: pick(runtime, "codex_model", "codexModel") || "",
  codex_session_mode: pick(runtime, "codex_session_mode", "codexSessionMode") || "",
  codex_api_base_url: pick(runtime, "codex_api_base_url", "codexApiBaseUrl") || "",
  codex_service_tier: pick(runtime, "codex_service_tier", "codexServiceTier") || "",
});

const normalizeResultSummary = (summary) => ({
  title: pick(summary, "title") || "",
});

const normalizeAiSummary = (summary) => ({
  merge_recommendation: pick(summary, "merge_recommendation", "mergeRecommendation") || "",
  summary_markdown: pick(summary, "summary_markdown", "summaryMarkdown") || "",
});

const normalizeCodex = (codex) => {
  const session = pick(codex, "session") || {};
  return {
    ...codex,
    session: {
      mode: pick(session, "mode") || "",
      thread_id: pick(session, "thread_id", "threadId") || "",
      resumed_from_thread_id: pick(session, "resumed_from_thread_id", "resumedFromThreadId") || "",
      cwd: pick(session, "cwd") || "",
    },
    timeline: Array.isArray(pick(codex, "timeline")) ? pick(codex, "timeline") : [],
    jsonl_lines: Array.isArray(pick(codex, "jsonl_lines", "jsonlLines")) ? pick(codex, "jsonl_lines", "jsonlLines") : [],
    stderr: pick(codex, "stderr") || "",
    output: pick(codex, "output") || "",
  };
};

const normalizeSummary = (data = {}) => {
  const run = normalizeRun(pick(data, "run") || {});
  const workerTasksSource = pick(data, "worker_tasks", "workerTasks") || run.worker_tasks || [];
  return {
    ...data,
    run,
    status_label: pick(data, "status_label", "statusLabel") || run.status_label || "",
    changed_files: Array.isArray(pick(data, "changed_files", "changedFiles")) ? pick(data, "changed_files", "changedFiles") : [],
    gate_summary: normalizeGateSummary(pick(data, "gate_summary", "gateSummary") || {}),
    worker_tasks: Array.isArray(workerTasksSource) ? workerTasksSource.map(normalizeWorkerTask) : [],
    documents: normalizeDocuments(pick(data, "documents") || {}),
    trace: normalizeTrace(pick(data, "trace") || {}),
    paths: normalizePaths(pick(data, "paths") || {}),
    runtime: normalizeRuntime(pick(data, "runtime") || {}),
    result_summary: normalizeResultSummary(pick(data, "result_summary", "resultSummary") || {}),
    ai_summary: normalizeAiSummary(pick(data, "ai_summary", "aiSummary") || {}),
    codex: normalizeCodex(pick(data, "codex") || {}),
    is_terminal: Boolean(pick(data, "is_terminal", "isTerminal")),
  };
};

const normalizeRunsPayload = (data = {}) => ({
  ...data,
  runs: Array.isArray(pick(data, "runs", "items")) ? pick(data, "runs", "items").map(normalizeRun) : [],
});

const resolveCreatedRunId = (payload) =>
  String(pick(payload, "run_id", "runId") || pick(pick(payload, "run") || {}, "id", "run_id", "runId") || "").trim();

const statusClass = (status) => {
  if (status === "succeeded" || status === "completed") return "succeeded";
  if (status === "failed" || status === "cancelled") return "failed";
  if (status === "running") return "running";
  if (status === "planned") return "planned";
  return "";
};

function canContinueWorkerTask(task) {
  return Boolean(task.thread_id) && task.status !== "planned";
}

function canResumeWorkerPipeline(workerTasks) {
  if (!Array.isArray(workerTasks) || !workerTasks.length) return false;
  const hasPlanned = workerTasks.some((task) => task.status === "planned");
  const hasFailedOrRunning = workerTasks.some((task) => ["failed", "running"].includes(task.status));
  const completedBlockingWorkers = workerTasks.some((task) => ["succeeded", "completed"].includes(task.status));
  return hasPlanned && !hasFailedOrRunning && completedBlockingWorkers;
}

const truncate = (value, size = 80) => {
  if (!value) return "-";
  return value.length > size ? `${value.slice(0, size)}...` : value;
};

const runtimeLabel = (runtime = {}) => {
  const mode = runtime.codex_dry_run ? "Dry-run 流程测试" : "真实 Codex 执行";
  const provider = runtime.codex_provider || "-";
  const codexMode = runtime.codex_mode || "-";
  const model = runtime.codex_model || "-";
  const tier = runtime.codex_service_tier ? `/${runtime.codex_service_tier}` : "";
  const sessionMode = runtime.codex_session_mode === "resume" ? "续用对话" : "新对话";
  return `${mode} · ${provider} · ${codexMode} · ${model}${tier} · ${sessionMode}`;
};

const escapeHtml = (value) =>
  String(value ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");

const api = async (path, options = {}) => {
  const response = await fetch(path, {
    headers: { "Content-Type": "application/json", ...(options.headers || {}) },
    ...options,
  });
  if (!response.ok) {
    const text = await response.text();
    throw new Error(text || `请求失败：${response.status}`);
  }
  return response.json();
};

async function loadRuns() {
  const data = normalizeRunsPayload(await api("/api/runs"));
  const list = $("run-list");
  list.innerHTML = "";
  if (!data.runs.length) {
    list.innerHTML = '<p class="message">暂无任务</p>';
    return;
  }
  data.runs.forEach((run) => {
    state.runStatuses[run.id] = run.status;
    const button = document.createElement("button");
    button.type = "button";
    button.className = `run-item ${run.id === state.selectedRunId ? "active" : ""}`;
    button.innerHTML = `<strong>${truncate(run.requirement, 56)}</strong><span>${run.status_label || run.status} · ${run.id}</span>`;
    button.addEventListener("click", () => selectRun(run.id));
    list.appendChild(button);
  });
}

function scrollToSection(id) {
  const target = $(id);
  if (!target) return;
  if (target.tagName === "DETAILS") {
    target.open = true;
  }
  target.scrollIntoView({ behavior: "smooth", block: "start" });
}

function triggerControl(id) {
  const target = $(id);
  if (!target || target.disabled) return;
  target.click();
}

function performGuideBehavior(action) {
  if (!action) return;
  if (action.behavior === "jump" && action.target) scrollToSection(action.target);
  if (action.behavior === "trigger" && action.target) triggerControl(action.target);
  if (action.behavior === "refresh") refreshCurrentRun().catch(console.error);
}

const guideTone = (status) => {
  if (["failed", "cancelled", "deploy_rejected", "temporal_start_failed"].includes(status)) return "danger";
  if (status === "completed") return "success";
  if (["technical_review", "spec_waiting", "deploy_waiting"].includes(status)) return "waiting";
  if (status) return "running";
  return "idle";
};

function buildGuideFocus(run, workerTasks, data) {
  if (!run.id) {
    return {
      title: "当前焦点",
      body: "选择一个任务后，这里会提示当前阶段最值得先看的文档、日志和审批动作。",
    };
  }
  if (run.status === "technical_review") {
    return {
      title: "当前焦点",
      body: data.documents?.technical_decisions
        ? "技术方案已生成，先核对选型、边界和风险，再决定是否批准。"
        : "技术方案阶段已开始，但文档还没写入，先刷新状态或查看日志。",
    };
  }
  if (run.status === "spec_waiting") {
    return {
      title: "当前焦点",
      body: "Spec 正在等待确认。优先检查范围、拆分和验收条件，再决定是否批准。",
    };
  }
  if (run.status === "deploy_waiting") {
    return {
      title: "当前焦点",
      body: "部署计划已生成。先确认香港服务器、远程目录、端口映射和健康检查地址，再批准部署。",
    };
  }
  if (["failed", "cancelled", "temporal_start_failed"].includes(run.status)) {
    return {
      title: "当前焦点",
      body: workerTasks.length
        ? "任务中断后，优先关注失败或仍在运行的 Worker、其 Thread ID 和最近事件。"
        : "任务中断后，先看主 Codex 日志，再回到 Temporal 调试和 Gate 结果排查。",
    };
  }
  if (run.status === "completed") {
    return {
      title: "当前焦点",
      body: "任务已完成。先看结果反馈、改动文件和 Acceptance Report，再决定后续集成动作。",
    };
  }
  if (run.status === "worker_executing") {
    return {
      title: "当前焦点",
      body: "任务仍在推进中。优先看 Worker 最近事件、依赖和主 Codex 会话输出。",
    };
  }
  return {
    title: "当前焦点",
    body: "先刷新当前任务状态，再根据阶段决定看日志、技术方案或 Worker 执行详情。",
  };
}

function buildGuideCommands(run) {
  if (!run.id) return [];
  if (run.status === "technical_review") {
    return [
      { label: "批准技术", command: "批准技术", behavior: "trigger", target: "approve-technical" },
      { label: "技术顾问", command: "技术顾问 <你的问题>", behavior: "jump", target: "technical-panel" },
      { label: "日志", command: "日志", behavior: "jump", target: "codex-panel" },
      { label: "状态", command: "状态", behavior: "refresh" },
    ];
  }
  if (run.status === "spec_waiting") {
    return [
      { label: "批准 Spec", command: "批准", behavior: "trigger", target: "approve-spec" },
      { label: "日志", command: "日志", behavior: "jump", target: "codex-panel" },
      { label: "状态", command: "状态", behavior: "refresh" },
      { label: "技术方案", command: "查看技术方案", behavior: "jump", target: "technical-panel" },
    ];
  }
  if (run.status === "deploy_waiting") {
    return [
      { label: "批准部署", command: "批准部署", behavior: "trigger", target: "approve-deploy" },
      { label: "部署计划", command: "查看部署计划", behavior: "jump", target: "plan-panel" },
      { label: "日志", command: "日志", behavior: "jump", target: "codex-panel" },
      { label: "状态", command: "状态", behavior: "refresh" },
    ];
  }
  if (["failed", "cancelled", "temporal_start_failed"].includes(run.status)) {
    return [
      { label: "日志", command: "日志", behavior: "jump", target: "codex-panel" },
      { label: "Worker", command: "查看 Worker", behavior: "jump", target: "worker-panel" },
      { label: "状态", command: "状态", behavior: "refresh" },
    ];
  }
  if (run.status === "completed") {
    return [
      { label: "结果反馈", command: "查看结果反馈", behavior: "jump", target: "result-panel" },
      { label: "日志", command: "日志", behavior: "jump", target: "codex-panel" },
      { label: "状态", command: "状态", behavior: "refresh" },
    ];
  }
  return [
    { label: "状态", command: "状态", behavior: "refresh" },
    { label: "日志", command: "日志", behavior: "jump", target: "codex-panel" },
    { label: "Worker", command: "查看 Worker", behavior: "jump", target: "worker-panel" },
  ];
}

function buildGuideChecklist(run, workerTasks) {
  if (!run.id) {
    return {
      title: "阶段检查",
      items: ["先从左侧选择一个已有任务，或者新建任务后再观察当前阶段。"],
    };
  }
  if (run.status === "technical_review") {
    return {
      title: "审批检查",
      items: [
        "确认技术方案是否覆盖架构、数据库、权限、测试和部署边界。",
        "对高风险点先追问技术顾问，再决定是否批准技术方案。",
        "批准前回看主 Codex 日志，确认方案生成过程中没有异常。",
      ],
    };
  }
  if (run.status === "spec_waiting") {
    return {
      title: "Spec 复核",
      items: [
        "先检查范围、Worker 拆分和验收条件是否完整。",
        "如果 Spec 和技术方案不一致，回到技术方案或日志面板交叉检查。",
        "确认无误后再点击批准 Spec。",
      ],
    };
  }
  if (run.status === "deploy_waiting") {
    return {
      title: "部署审批",
      items: [
        "确认部署计划里的服务器、SSH 端口、远程目录和公网健康检查地址。",
        "确认部署不会覆盖不相关服务，再点击批准部署。",
        "如果端口或目录不对，先拒绝部署并补充原因。",
      ],
    };
  }
  if (["failed", "cancelled", "temporal_start_failed"].includes(run.status)) {
    const workerTip = workerTasks.length
      ? "结合失败 Worker 的 Thread ID、最近事件和允许路径判断阻塞点。"
      : "如果没有 Worker 卡片，优先展开 Temporal 调试检查调度和重试。";
    return {
      title: "失败排查",
      items: [
        "先看 Codex 日志，确认 stderr、JSONL 和最终回答里最早出现的异常。",
        workerTip,
        "再对照 Gate、Temporal Workflow 和 Artifacts 路径定位根因。",
      ],
    };
  }
  if (run.status === "completed") {
    return {
      title: "交付复核",
      items: [
        "阅读 Acceptance Report、结果反馈和改动文件列表。",
        "确认 Gate 结果与最终建议一致，再决定合并或继续迭代。",
      ],
    };
  }
  return {
    title: "执行观察",
    items: [
      "优先看 Worker 最近事件和主 Codex 日志，确认是否仍在推进。",
      "必要时刷新当前任务，避免盯着过时的状态快照。",
    ],
  };
}

function buildConsoleGuide(data) {
  const summary = normalizeSummary(data);
  const run = summary.run || {};
  const trace = summary.trace || {};
  const session = summary.codex?.session || {};
  const workerTasks = summary.worker_tasks || run.worker_tasks || [];
  const guide = {
    phase: summary.status_label || run.status_label || run.status || "等待选择任务",
    tone: guideTone(run.status),
    callout: "选择一个任务后，这里会显示当前阶段、审批入口、失败排查和日志导航。",
    focus: buildGuideFocus(run, workerTasks, summary),
    commands: buildGuideCommands(run),
    checklist: buildGuideChecklist(run, workerTasks),
    actions: [],
    navigation: [],
  };

  if (!run.id) {
    return guide;
  }

  const failedWorker = workerTasks.find(
    (task) => ["failed", "running"].includes(task.status) && task.thread_id,
  );

  if (run.status === "technical_review") {
    guide.callout = "技术方案已生成，先看技术文档，再决定是否批准或继续追问。";
    guide.actions = [
      { label: "查看技术方案", description: "滚动到技术文档", behavior: "jump", target: "technical-panel" },
      { label: "批准技术方案", description: "直接发送批准", behavior: "trigger", target: "approve-technical" },
      { label: "查看 Codex 日志", description: "定位到主会话输出", behavior: "jump", target: "codex-panel" },
    ];
  } else if (run.status === "spec_waiting") {
    guide.callout = "Spec 已等待确认，优先核对范围、拆分和验收，再决定是否批准。";
    guide.actions = [
      { label: "查看 Spec", description: "滚动到 Spec 文档", behavior: "jump", target: "spec-panel" },
      { label: "批准 Spec", description: "继续进入实现阶段", behavior: "trigger", target: "approve-spec" },
      { label: "查看日志", description: "回看生成过程", behavior: "jump", target: "codex-panel" },
    ];
  } else if (run.status === "deploy_waiting") {
    guide.callout = "部署计划已生成。确认服务器、目录和端口后再批准真实部署。";
    guide.actions = [
      { label: "批准部署", description: "开始远程部署", behavior: "trigger", target: "approve-deploy" },
      { label: "查看部署计划", description: "滚动到部署计划", behavior: "jump", target: "plan-panel" },
      { label: "查看日志", description: "回看部署前检查", behavior: "jump", target: "codex-panel" },
    ];
  } else if (["failed", "cancelled", "temporal_start_failed"].includes(run.status)) {
    guide.callout = "任务出现失败或中断。先看 Codex 日志，再对照 Worker 和 Temporal 调试信息。";
    guide.actions = [
      { label: "查看 Codex 日志", description: "先看 stderr / JSONL", behavior: "jump", target: "codex-panel" },
      { label: "检查 Worker", description: "定位失败 worker", behavior: "jump", target: "worker-panel" },
      { label: "展开 Temporal 调试", description: "查看 Activity 轨迹", behavior: "jump", target: "flow-panel" },
    ];
  } else if (run.status === "completed") {
    guide.callout = "任务已完成。先看结果反馈、改动文件和报告，再决定后续合并动作。";
    guide.actions = [
      { label: "查看结果反馈", description: "阅读总结和 Gate", behavior: "jump", target: "result-panel" },
      { label: "查看报告", description: "滚动到 Plan / 报告", behavior: "jump", target: "plan-panel" },
      { label: "查看完整日志", description: "复盘执行过程", behavior: "jump", target: "codex-panel" },
    ];
  } else {
    guide.callout = "任务仍在推进中。优先观察 worker 状态和主 Codex 日志，必要时手动刷新。";
    guide.actions = [
      { label: "查看 Worker", description: "关注依赖和最近事件", behavior: "jump", target: "worker-panel" },
      { label: "查看 Codex 日志", description: "检查主会话输出", behavior: "jump", target: "codex-panel" },
      { label: "刷新当前任务", description: "重新拉取最新摘要", behavior: "refresh" },
    ];
  }

  guide.navigation = [
    { label: "Run ID", value: trace.run_id || run.id || "-", target: "overview-panel" },
    { label: "Temporal Workflow", value: trace.temporal_workflow_id || run.temporal_workflow_id || "-", target: "flow-panel" },
    { label: "Codex Thread", value: session.thread_id || trace.thread_id || "-", target: "codex-panel" },
  ];
  if (failedWorker) {
    guide.navigation.push({
      label: "重点 Worker",
      value: `${failedWorker.role} · ${failedWorker.thread_id}`,
      target: "worker-panel",
    });
  }
  if (summary.paths?.artifacts_dir) {
    guide.navigation.push({
      label: "Artifacts",
      value: summary.paths.artifacts_dir,
      target: "result-panel",
    });
  }
  return guide;
}

function renderOverviewActions(actions) {
  const container = $("next-action-list");
  container.innerHTML = "";
  if (!actions.length) {
    container.innerHTML = "<p>暂无建议</p>";
    return;
  }
  actions.forEach((action) => {
    const button = document.createElement("button");
    button.type = "button";
    button.className = `overview-action ${action.behavior === "trigger" ? "" : "secondary"}`.trim();
    const label = document.createElement("span");
    label.textContent = action.label;
    const description = document.createElement("small");
    description.textContent = action.description || "";
    button.append(label, description);
    button.addEventListener("click", () => performGuideBehavior(action));
    container.appendChild(button);
  });
}

function renderFocusSummary(focus) {
  const container = $("focus-summary");
  if (!container) return;
  container.textContent = focus?.body || "暂无焦点信息";
}

function renderCommandHints(commands) {
  const container = $("command-hints");
  if (!container) return;
  container.innerHTML = "";
  if (!commands.length) {
    container.innerHTML = "<p>当前阶段暂无快捷命令提示</p>";
    return;
  }
  commands.forEach((command) => {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "command-chip";
    const label = document.createElement("span");
    label.textContent = command.label;
    const code = document.createElement("code");
    code.textContent = command.command;
    button.append(label, code);
    button.addEventListener("click", () => performGuideBehavior(command));
    container.appendChild(button);
  });
}

function renderStatusChecklist(checklist, tone) {
  const title = $("checklist-title");
  const container = $("status-checklist");
  if (!title || !container) return;
  title.textContent = checklist?.title || "阶段检查";
  container.className = `status-checklist ${tone || "idle"}`;
  container.innerHTML = "";
  const items = checklist?.items || [];
  if (!items.length) {
    container.innerHTML = "<p>暂无阶段提示</p>";
    return;
  }
  const list = document.createElement("ul");
  items.forEach((item) => {
    const row = document.createElement("li");
    row.textContent = item;
    list.appendChild(row);
  });
  container.appendChild(list);
}

function renderOverviewNavigation(items) {
  const container = $("log-navigation");
  container.innerHTML = "";
  if (!items.length) {
    container.innerHTML = "<p>暂无导航信息</p>";
    return;
  }
  items.forEach((item) => {
    const wrapper = document.createElement("button");
    wrapper.type = "button";
    wrapper.className = "overview-action secondary trace-item";
    const label = document.createElement("span");
    label.textContent = item.label;
    const value = document.createElement("code");
    value.textContent = item.value || "-";
    wrapper.append(label, value);
    wrapper.addEventListener("click", () => {
      if (item.target) scrollToSection(item.target);
    });
    container.appendChild(wrapper);
  });
}

function renderOverview(data) {
  const guide = buildConsoleGuide(data);
  $("overview-phase").textContent = guide.phase;
  $("status-callout").className = `status-callout ${guide.tone}`;
  $("status-callout").textContent = guide.callout;
  renderFocusSummary(guide.focus);
  renderCommandHints(guide.commands);
  renderOverviewActions(guide.actions);
  renderOverviewNavigation(guide.navigation);
  renderStatusChecklist(guide.checklist, guide.tone);
}

function renderSteps(steps) {
  const track = $("step-track");
  track.innerHTML = "";
  if (!steps.length) {
    track.textContent = "暂无步骤";
    return;
  }
  steps.forEach((step) => {
    const item = document.createElement("div");
    item.className = `step ${statusClass(step.status)}`;
    const executor = step.executor || "平台";
    const codexBadge = step.is_codex_step ? '<span class="step-badge codex">Codex</span>' : "";
    const temporalActivity = step.temporal_activity_id
      ? `
        <span class="step-id">Temporal活动ID：${escapeHtml(step.temporal_activity_id)}</span>
        <span class="step-id">活动类型：${escapeHtml(step.temporal_activity_type)}</span>
        <span class="step-id">Scheduled事件ID：${escapeHtml(step.temporal_scheduled_event_id)}</span>
      `
      : '<span class="step-id">Temporal活动：未绑定</span>';
    item.innerHTML = `
      <strong>${escapeHtml(step.name)}</strong>
      <span>${escapeHtml(step.status)} · 第 ${escapeHtml(step.attempt)} 次</span>
      <span class="step-id">平台ID：${escapeHtml(step.id)}</span>
      ${temporalActivity}
      <p>${escapeHtml(step.description || "暂无说明")}</p>
      <div class="step-meta">
        <span class="step-badge">${escapeHtml(executor)}</span>
        ${codexBadge}
      </div>
    `;
    track.appendChild(item);
  });
}

function renderWorkerTasks(workerTasks) {
  const list = $("worker-plan-list");
  list.innerHTML = "";
  if (!workerTasks.length) {
    list.textContent = "暂无 worker 计划";
    $("worker-state").textContent = "等待生成";
    return;
  }
  workerTasks.forEach((task) => {
    const item = document.createElement("article");
    item.className = `worker-card ${statusClass(task.status)}`;
    const allowedPaths = task.allowed_paths?.length ? task.allowed_paths.join("\n") : "-";
    const dependsOn = task.depends_on?.length ? task.depends_on.join(", ") : "-";
    const changedFiles = task.changed_files?.length ? task.changed_files.join("\n") : "-";
    const snapshot = task.execution_snapshot || {};
    const paths = task.execution_paths || {};
    const outputExcerpt = snapshot.output_excerpt || task.last_summary || "";
    const latestEvent = snapshot.latest_event || "";
    item.innerHTML = `
      <div class="worker-card-header">
        <div>
          <strong>${escapeHtml(task.codex_label || `Codex #${task.sequence}`)}</strong>
          <small>${escapeHtml(task.role)}</small>
        </div>
        <span>${escapeHtml(task.status_label || task.status)}</span>
      </div>
      <section class="worker-objective">
        <span>执行任务</span>
        <p>${escapeHtml(task.objective || "-")}</p>
      </section>
      <dl>
        <div><dt>阶段</dt><dd>${escapeHtml(task.stage || "-")}</dd></div>
        <div><dt>依赖</dt><dd>${escapeHtml(dependsOn)}</dd></div>
        <div><dt>Thread ID</dt><dd>${escapeHtml(task.thread_id || "-")}</dd></div>
        <div><dt>事件数</dt><dd>${escapeHtml(snapshot.event_count ?? 0)}</dd></div>
        <div><dt>改动文件</dt><dd><pre>${escapeHtml(changedFiles)}</pre></dd></div>
        <div><dt>允许路径</dt><dd><pre>${escapeHtml(allowedPaths)}</pre></dd></div>
      </dl>
      <details class="worker-details" open>
        <summary>最近执行内容</summary>
        <pre>${escapeHtml(latestEvent || outputExcerpt || "暂无 Codex 输出")}</pre>
      </details>
      <details class="worker-details">
        <summary>日志和产物路径</summary>
        <dl>
          <div><dt>目录</dt><dd>${escapeHtml(paths.worker_dir || "-")}</dd></div>
          <div><dt>Prompt</dt><dd>${escapeHtml(paths.prompt || "-")}</dd></div>
          <div><dt>JSONL</dt><dd>${escapeHtml(paths.events || "-")}</dd></div>
          <div><dt>Output</dt><dd>${escapeHtml(paths.output || "-")}</dd></div>
          <div><dt>STDERR</dt><dd>${escapeHtml(paths.stderr || "-")}</dd></div>
          <div><dt>Session</dt><dd>${escapeHtml(paths.session || "-")}</dd></div>
        </dl>
      </details>
      <div class="worker-actions">
        <button
          type="button"
          class="secondary worker-continue"
          data-worker-id="${escapeHtml(task.id)}"
          ${canContinueWorkerTask(task) ? "" : "disabled"}
        >${task.status === "running" ? "接管继续" : "继续"}</button>
      </div>
    `;
    const continueButton = item.querySelector(".worker-continue");
    continueButton?.addEventListener("click", () => continueWorker(task));
    list.appendChild(item);
  });
  if (canResumeWorkerPipeline(workerTasks)) {
    const resumeCard = document.createElement("article");
    resumeCard.className = "worker-card worker-resume-card";
    resumeCard.innerHTML = `
      <div class="worker-card-header">
        <div>
          <strong>继续后续 Worker</strong>
          <small>失败 Worker 已修复后，从未执行的 worker 继续推进。</small>
        </div>
        <span>可继续</span>
      </div>
      <section class="worker-objective">
        <span>执行说明</span>
        <p>继续执行仍处于 planned 的 Codex worker，并重新聚合 worker pipeline 结果。</p>
      </section>
      <div class="worker-actions">
        <button type="button" class="success" id="resume-worker-pipeline">继续后续 Worker</button>
      </div>
    `;
    resumeCard.querySelector("#resume-worker-pipeline")?.addEventListener("click", resumeWorkerPipeline);
    list.appendChild(resumeCard);
  }
  const runningCount = workerTasks.filter((task) => task.status === "running").length;
  const completedCount = workerTasks.filter((task) => ["succeeded", "completed"].includes(task.status)).length;
  $("worker-state").textContent = `${completedCount} / ${workerTasks.length} 完成${runningCount ? `，${runningCount} 执行中` : ""}`;
}

function renderCodexLog(codex) {
  codex = normalizeCodex(codex || {});
  const timeline = codex.timeline || [];
  const session = codex.session || {};
  const sessionRows = [
    `模式：${session.mode || "-"}`,
    `Thread ID：${session.thread_id || "-"}`,
    `续用来源：${session.resumed_from_thread_id || "-"}`,
    `工作目录：${session.cwd || "-"}`,
  ];
  const timelineHtml = timeline.length
    ? timeline
        .slice(-120)
        .map(
          (item) => `
            <article class="codex-event ${escapeHtml(item.kind)}">
              <div class="codex-event-title">
                <strong>${escapeHtml(item.title)}</strong>
                ${item.meta ? `<span>${escapeHtml(item.meta)}</span>` : ""}
              </div>
              <pre>${escapeHtml(item.body)}</pre>
            </article>
          `
        )
        .join("")
    : '<p class="codex-empty">暂无 Codex 对话输出</p>';

  const rawLines = [];
  if (codex.jsonl_lines?.length) {
    rawLines.push("## JSONL 事件");
    rawLines.push(...codex.jsonl_lines.slice(-200));
  }
  if (codex.stderr) {
    rawLines.push("", "## STDERR", codex.stderr);
  }
  if (codex.output) {
    rawLines.push("", "## 最终回答", codex.output);
  }
  const rawText = rawLines.join("\n") || "暂无 Codex 原始输出";
  const readableText =
    timeline.map((item) => `${item.title}${item.meta ? ` (${item.meta})` : ""}\n${item.body}`).join("\n\n") ||
    "暂无 Codex 对话输出";

  $("codex-log").innerHTML = `
    <div class="codex-session">
      ${sessionRows.map((row) => `<span>${escapeHtml(row)}</span>`).join("")}
    </div>
    <div class="codex-timeline">${timelineHtml}</div>
    <details class="raw-log">
      <summary>原始 JSONL / STDERR</summary>
      <pre>${escapeHtml(rawText)}</pre>
    </details>
  `;
  if (state.terminal && readableText !== state.terminalText) {
    state.terminalText = readableText;
    state.terminal.clear();
    state.terminal.write(readableText.replace(/\n/g, "\r\n"));
  }
  $("codex-state").textContent = codex.jsonl_lines?.length ? "已有输出" : "等待输出";
}

function renderResult(data) {
  data = normalizeSummary(data);
  const changed = data.changed_files || [];
  const run = data.run || {};
  const paths = data.paths || {};
  const resultSummary = data.result_summary || {};
  const gateSummary = data.gate_summary || { passed: 0, failed: 0, total: 0 };
  const gates = run.gate_results || [];
  const aiSummary = data.ai_summary || {};
  const changedHtml = changed.length
    ? `<ul>${changed.map((file) => `<li>${file}</li>`).join("")}</ul>`
    : "<p>暂无文件改动记录。</p>";
  const gateHtml = gates.length
    ? `<ul>${gates
        .map((gate) => `<li>${gate.gate_name}：${gate.passed ? "通过" : "失败"} (${gate.command || "-"})</li>`)
        .join("")}</ul>`
    : "<p>暂无 gate 结果。</p>";

  $("result-summary").innerHTML = `
    <p><strong>${resultSummary.title || "结果反馈"}</strong></p>
    <p><strong>AI 建议：</strong>${aiSummary.merge_recommendation || "等待任务完成"}</p>
    <p>Gate：通过 ${gateSummary.passed}，失败 ${gateSummary.failed}，总数 ${gateSummary.total}。</p>
    <p>改动文件：</p>
    ${changedHtml}
    <p>检查结果：</p>
    ${gateHtml}
    ${aiSummary.summary_markdown ? `<pre class="document">${aiSummary.summary_markdown}</pre>` : ""}
  `;
  $("result-state").textContent = data.is_terminal ? "已生成" : "执行中";
  $("path-list").innerHTML = `
    <div>项目路径：${paths.project_path || "-"}</div>
    <div>Worktree：${paths.worktree_path || "-"}</div>
    <div>Artifacts：${paths.artifacts_dir || "-"}</div>
  `;
}

function renderSummary(data) {
  data = normalizeSummary(data);
  const run = data.run || {};
  const documents = data.documents || {};
  const changedFiles = data.changed_files || [];
  const gateSummary = data.gate_summary || { passed: 0, total: 0 };
  const paths = data.paths || {};
  $("run-title").textContent = `${truncate(run.requirement, 120)} · ${run.id}`;
  $("status-label").textContent = data.status_label || run.status_label || run.status || "未知状态";
  $("gate-label").textContent = `${gateSummary.passed} / ${gateSummary.total}`;
  $("changed-count").textContent = `${changedFiles.length}`;
  $("worktree-label").textContent = truncate(paths.worktree_path, 120);
  $("execution-mode-label").textContent = truncate(runtimeLabel(data.runtime || {}), 120);
  $("refresh-current-run").disabled = false;
  $("approve-technical").disabled = run.status !== "technical_review";
  $("approve-spec").disabled = run.status !== "spec_waiting";
  $("approve-deploy").disabled = run.status !== "deploy_waiting";

  renderOverview(data);
  renderSteps(run.steps || []);
  renderWorkerTasks(data.worker_tasks || run.worker_tasks || []);
  $("technical-content").textContent = documents.technical_decisions || "暂无技术方案内容";
  $("spec-content").textContent = documents.spec || "暂无 Spec 内容";
  $("plan-content").textContent =
    documents.acceptance_report ||
    documents.deployment_plan ||
    documents.worker_plan ||
    documents.plan ||
    documents.review ||
    "暂无 Plan 或报告内容";
  $("technical-state").textContent = documents.technical_decisions ? "已生成" : "等待生成";
  $("spec-state").textContent = documents.spec ? "已生成" : "等待生成";
  $("report-state").textContent = documents.acceptance_report ? "已生成" : "等待生成";
  renderCodexLog(data.codex || {});
  renderResult(data);
}

async function loadSummary(runId) {
  const data = normalizeSummary(await api(`/api/runs/${runId}/summary`));
  renderSummary(data);
}

async function refreshCurrentRun() {
  if (!state.selectedRunId) return;
  const button = $("refresh-current-run");
  button.disabled = true;
  button.textContent = "刷新中";
  try {
    await loadSummary(state.selectedRunId);
    await loadRuns();
    connectStream(state.selectedRunId);
  } finally {
    button.textContent = "刷新当前任务";
    button.disabled = !state.selectedRunId;
  }
}

function connectStream(runId) {
  if (state.stream) state.stream.close();
  const stream = new EventSource(`/api/runs/${runId}/stream`);
  state.stream = stream;
  stream.addEventListener("run", (event) => {
    const data = normalizeSummary(JSON.parse(event.data));
    const previousStatus = state.runStatuses[runId];
    renderSummary(data);
    state.runStatuses[runId] = data.run.status;
    if (previousStatus !== data.run.status || data.is_terminal) {
      loadRuns().catch(console.error);
    }
    if (data.is_terminal) stream.close();
  });
  stream.addEventListener("error", () => {
    stream.close();
  });
}

async function selectRun(runId) {
  state.selectedRunId = runId;
  await loadRuns();
  await loadSummary(runId);
  connectStream(runId);
}

async function createRun(event) {
  event.preventDefault();
  const message = $("form-message");
  message.textContent = "正在创建任务...";
  const payload = {
    requirement: $("requirement").value.trim(),
    project_path: $("project-path").value.trim() || null,
    base_ref: $("base-ref").value.trim() || "HEAD",
    repo_url: null,
    codex_session_mode: $("codex-session-mode").value,
  };
  try {
    const created = await api("/api/runs", {
      method: "POST",
      body: JSON.stringify(payload),
    });
    const runId = resolveCreatedRunId(created);
    message.textContent = runId ? `已创建：${runId}` : "已创建任务，请从最近任务里选择。";
    $("requirement").value = "";
    await loadRuns();
    if (runId) {
      await selectRun(runId);
    }
  } catch (error) {
    message.textContent = error.message;
  }
}

async function approveSpec() {
  if (!state.selectedRunId) return;
  await api(`/api/runs/${state.selectedRunId}/approve-spec`, {
    method: "POST",
    body: JSON.stringify({ feedback: "Spec approved from console. Continue implementation." }),
  });
  await loadSummary(state.selectedRunId);
}

async function approveTechnical() {
  if (!state.selectedRunId) return;
  await api(`/api/runs/${state.selectedRunId}/approve-technical`, {
    method: "POST",
    body: JSON.stringify({
      feedback: "Technical decisions approved from console. Continue to Spec generation.",
    }),
  });
  await loadSummary(state.selectedRunId);
}

async function approveDeploy() {
  if (!state.selectedRunId) return;
  await api(`/api/runs/${state.selectedRunId}/approve-deploy`, {
    method: "POST",
    body: JSON.stringify({
      feedback: "Deployment approved from console. Continue remote deployment.",
    }),
  });
  await loadSummary(state.selectedRunId);
}

async function continueWorker(task) {
  if (!state.selectedRunId || !task?.id) return;
  const instruction = window.prompt(`继续 ${task.role}：请输入本轮指令`, "继续完善，并列出修改文件和验证证据。");
  if (!instruction || instruction.trim().length < 3) return;
  const button = document.querySelector(`.worker-continue[data-worker-id="${CSS.escape(task.id)}"]`);
  if (button) {
    button.disabled = true;
    button.textContent = "执行中";
  }
  try {
    const result = await api(`/api/runs/${state.selectedRunId}/workers/${task.id}/continue`, {
      method: "POST",
      body: JSON.stringify({ instruction: instruction.trim() }),
    });
    await loadSummary(state.selectedRunId);
    if (result.status === "succeeded") {
      const shouldResume = window.confirm("这个 Worker 已继续成功。是否马上继续执行后续等待中的 Codex Worker？");
      if (shouldResume) {
        await resumeWorkerPipeline();
      }
    }
  } catch (error) {
    window.alert(error.message);
  } finally {
    if (button) {
      button.textContent = "继续";
    }
  }
}

async function resumeWorkerPipeline() {
  if (!state.selectedRunId) return;
  const button = $("resume-worker-pipeline");
  if (button) {
    button.disabled = true;
    button.textContent = "继续中";
  }
  try {
    await api(`/api/runs/${state.selectedRunId}/resume-workers`, {
      method: "POST",
      body: JSON.stringify({}),
    });
    await loadSummary(state.selectedRunId);
    connectStream(state.selectedRunId);
  } catch (error) {
    window.alert(error.message);
  } finally {
    if (button) {
      button.disabled = false;
      button.textContent = "继续后续 Worker";
    }
  }
}

const exportedApi = {
  buildConsoleGuide,
  guideTone,
  runtimeLabel,
  statusClass,
  canResumeWorkerPipeline,
};

if (typeof module !== "undefined" && module.exports) {
  module.exports = exportedApi;
}

if (typeof window !== "undefined") {
  window.AgenticConsoleApp = exportedApi;
}

if (typeof document !== "undefined") {
  document.addEventListener("DOMContentLoaded", async () => {
    if (window.Terminal) {
      state.terminal = new window.Terminal({
        convertEol: true,
        cursorBlink: false,
        fontSize: 12,
        theme: { background: "#0b1020", foreground: "#d6e4ff" },
      });
      state.terminal.open($("codex-terminal"));
      state.terminal.write("等待 Codex 输出...");
    } else {
      document.body.classList.add("no-xterm");
    }
    $("create-run-form").addEventListener("submit", createRun);
    $("refresh-runs").addEventListener("click", loadRuns);
    $("refresh-current-run").addEventListener("click", refreshCurrentRun);
    $("approve-technical").addEventListener("click", approveTechnical);
    $("approve-spec").addEventListener("click", approveSpec);
    $("approve-deploy").addEventListener("click", approveDeploy);
    $("project-path").value = "/mnt/d/桌面/养虾一梯队/agentic-sdlc-platform";
    renderOverview({});
    await loadRuns();
  });
}
