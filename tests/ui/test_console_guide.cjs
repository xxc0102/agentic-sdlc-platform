const test = require("node:test");
const assert = require("node:assert/strict");

global.window = {};
global.document = {
  addEventListener() {},
  body: { classList: { add() {} } },
  getElementById() {
    return null;
  },
};

const { buildConsoleGuide } = require("../../app/ui/app.js");

test("technical review guide exposes approval-oriented command shortcuts", () => {
  const guide = buildConsoleGuide({
    run: {
      id: "15676561-612f-48ce-8ff4-e3ca14d9e0c2",
      status: "technical_review",
    },
    status_label: "等待确认技术方案",
    trace: {
      run_id: "15676561-612f-48ce-8ff4-e3ca14d9e0c2",
      temporal_workflow_id: "sdlc-15676561-612f-48ce-8ff4-e3ca14d9e0c2",
    },
    codex: {
      session: {
        thread_id: "thread-main",
      },
    },
  });

  assert.equal(guide.focus.title, "当前焦点");
  assert.match(guide.focus.body, /技术方案/);
  assert.deepEqual(
    guide.commands.map((item) => item.command),
    ["批准技术", "技术顾问 <你的问题>", "日志", "状态"],
  );
  assert.equal(guide.actions[0].label, "查看技术方案");
});

test("failed guide surfaces triage checklist and worker log routing", () => {
  const guide = buildConsoleGuide({
    run: {
      id: "15676561-612f-48ce-8ff4-e3ca14d9e0c2",
      status: "failed",
    },
    status_label: "失败",
    worker_tasks: [
      {
        role: "frontend_worker",
        status: "failed",
        thread_id: "worker-thread-1",
      },
    ],
  });

  assert.equal(guide.checklist.title, "失败排查");
  assert.match(guide.checklist.items[0], /日志/);
  assert.equal(guide.actions[0].label, "查看 Codex 日志");
  assert.equal(guide.navigation.at(-1).label, "重点 Worker");
});

test("guide supports backend contract aliases and status variants", () => {
  const guide = buildConsoleGuide({
    run: {
      id: "15676561-612f-48ce-8ff4-e3ca14d9e0c2",
      status: "technical-review-pending",
    },
    statusLabel: "等待确认技术方案",
    trace: {
      runId: "15676561-612f-48ce-8ff4-e3ca14d9e0c2",
      temporalWorkflowId: "sdlc-15676561-612f-48ce-8ff4-e3ca14d9e0c2",
    },
    codex: {
      session: {
        threadId: "thread-main",
      },
    },
    documents: {
      technicalDecisions: "# Technical Decisions\n\n继续使用 FastAPI。",
    },
    workerTasks: [
      {
        role: "frontend_worker",
        status: "running",
        threadId: "worker-thread-1",
      },
    ],
    paths: {
      artifactsDir: "/tmp/artifacts/run-1",
    },
  });

  assert.equal(guide.phase, "等待确认技术方案");
  assert.match(guide.focus.body, /技术方案/);
  assert.deepEqual(
    guide.commands.map((item) => item.command),
    ["批准技术", "技术顾问 <你的问题>", "日志", "状态"],
  );
  assert.equal(guide.actions[0].label, "查看技术方案");
  assert.equal(guide.navigation[1].value, "sdlc-15676561-612f-48ce-8ff4-e3ca14d9e0c2");
  assert.equal(guide.navigation[2].value, "thread-main");
  assert.equal(guide.navigation.at(-1).label, "Artifacts");
});
