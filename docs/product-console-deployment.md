# 中文工作台部署方案

记录日期：2026-05-12

## 目标

把当前只能通过 `/docs`、Temporal UI、artifacts 文件夹分散操作的流程，部署成第一版中文工作台。

第一版聚焦三个问题：

- 用户不用手写 JSON 创建任务。
- 执行中的 Codex 日志可以在网页里查看。
- 任务结束后页面直接展示结果摘要、产物、gate、改动文件。

## 当前保留的核心架构

- FastAPI 继续提供平台 API。
- Temporal 继续负责 SDLCWorkflow 调度。
- Worker 继续执行 spec、plan、worktree、implementation、gate、report。
- Codex 继续通过 `codex exec --json --output-last-message` 执行。
- artifacts 和 worktrees 继续作为可审计结果存储。

## 本次落地范围

本次改动已经落到代码中，不只是方案记录。

### 后端接口

- `GET /api/runs`：返回最近任务列表。
- `GET /api/runs/{run_id}/summary`：返回任务摘要、关键产物内容、Codex 输出、gate、改动文件。
- `GET /api/runs/{run_id}/codex-log`：返回 Codex JSONL、stderr、最后回答。
- `GET /api/runs/{run_id}/stream`：用 SSE 推送任务状态和 Codex 日志快照。

这些接口都复用原有 run、step、CodexCall、GateResult、Artifact 数据，不改变 Temporal workflow 的执行路径。

### 前端入口

- `GET /` 跳转到中文工作台。
- `GET /console` 打开中文工作台；静态文件实际从 `/ui/index.html`、`/ui/app.js`、`/ui/styles.css` 提供。
- 页面包含：
  - 新建任务表单。
  - 最近任务列表。
  - 任务步骤进度。
  - Worker 计划展示。
  - Spec 审批按钮。
  - Codex 日志窗口。
  - Gate 结果。
  - 最终结果摘要。
  - artifacts 和 worktree 路径。

## 修改的文件

### 后端

```text
app/api/runs.py
```

新增内容：

- 最近任务列表接口：`GET /api/runs`
- Codex 日志读取接口：`GET /api/runs/{run_id}/codex-log`
- 任务汇总接口：`GET /api/runs/{run_id}/summary`
- 任务状态 SSE 接口：`GET /api/runs/{run_id}/stream`
- 中文状态映射：例如 `completed` 显示为 `已完成`
- 汇总逻辑：读取 spec、plan、review、acceptance-report、Codex JSONL、stderr、最终回答、gate 结果、changed files

```text
app/main.py
```

新增内容：

- 挂载静态目录：`/ui`
- 根路径 `/` 跳转到 `/console`
- `/console` 返回中文工作台页面

### 前端

```text
app/ui/index.html
app/ui/styles.css
app/ui/app.js
```

作用：

- `index.html`：中文工作台页面结构
- `styles.css`：页面布局、任务列表、状态卡片、日志窗口样式
- `app.js`：调用平台 API，创建任务、审批 spec、加载任务列表、显示摘要、连接 SSE

### 测试

```text
tests/test_console_api.py
```

覆盖内容：

- `/console` 能返回中文工作台页面
- `GET /api/runs` 能按最近顺序返回任务
- `GET /api/runs/{run_id}/codex-log` 能读取 JSONL、stderr、最终回答
- `GET /api/runs/{run_id}/summary` 能汇总 artifacts、gate、Codex 输出和改动文件

## 用户使用流程

### 1. 启动平台

```bash
cd /mnt/d/桌面/养虾一梯队/agentic-sdlc-platform
bash scripts/dev-start.sh
bash scripts/run-worker.sh --background
```

### 2. 打开中文工作台

```text
http://127.0.0.1:8000/console
```

也可以打开根路径：

```text
http://127.0.0.1:8000/
```

根路径会自动跳转到 `/console`。

### 3. 创建任务

在左侧“新建任务”里填写：

```text
需求：给 README.md 增加一个项目测试说明章节
项目路径：/mnt/d/桌面/养虾一梯队/agentic-sdlc-platform
Base Ref：HEAD
```

点击“创建任务”。

### 4. 审批 Spec

任务创建后，Temporal workflow 会先生成 spec，然后进入 `spec_waiting`。

页面右上角“批准 Spec”按钮变为可点击后，点击它继续后续流程。

### 5. 查看执行过程

页面会显示：

- 当前任务状态
- Gate 通过数量
- 改动文件数量
- Worktree 路径
- 流程步骤
- Spec
- Plan 或验收报告
- Codex JSONL、stderr、最终回答
- Gate 结果
- artifacts 路径

## 页面与旧工具的关系

| 工具 | 现在用途 |
| --- | --- |
| `/console` | 日常使用入口，创建任务、审批、看进度、看结果 |
| `/docs` | API 调试和接口结构查看 |
| Temporal UI | 查看 Temporal workflow 历史、activity、重试、失败原因 |
| artifacts | 审计原始产物和日志 |
| worktrees | 查看 Codex 实际修改出来的隔离代码 |

## dry-run 和真实 Codex

当前中文工作台不直接切换 `CODEX_DRY_RUN`，它读取后端当前运行模式。

如果 `.runtime/runtime.env` 是：

```bash
export CODEX_DRY_RUN="true"
```

则工作台创建的任务会走 dry-run，不消耗 Codex 额度。

如果要真实调用 Codex，需要先用真实模式启动：

```bash
cd /mnt/d/桌面/养虾一梯队/agentic-sdlc-platform
bash scripts/dev-stop.sh
bash scripts/start-with-proxy-codex.sh
```

注意：真实模式会调用 `codex exec`，会消耗 CLIProxyAPI/Codex 账号额度，并会在隔离 worktree 中真实修改文件。

## Codex 真实会话续用

工作台的新建任务表单新增“Codex 会话”选项：

- `续用上次真实对话`：后端会查找同一 `project_path` 上一次成功的 Codex 调用，从 JSONL 或数据库中取得真实 `thread_id`，然后用 `codex exec resume <thread_id>` 继续执行。
- `每次新建对话`：保持原有行为，创建新的隔离 worktree，并用 `codex exec -C <worktree>` 开新会话。

真实模式启动脚本默认：

```bash
export CODEX_SESSION_MODE="${CODEX_SESSION_MODE:-resume}"
```

需要注意：`codex exec resume` 当前不支持 `-C/--cd`，因此平台在 resume 模式下会复用上一轮 Codex 所在的 worktree，保证会话和代码现场一致。如果没有找到同一项目的历史 `thread_id`，会自动退回 fresh 模式。

会话信息会写入：

```text
artifacts/<run_id>/codex/session.json
```

工作台会显示：

```text
模式
Thread ID
续用来源
工作目录
```

## Manager Agent 和 Worker 计划

workflow 现在在 `generate_plan` 之后、`prepare_worktree` 之前新增一步：

```text
generate_worker_plan
```

这一阶段的职责是让 Manager Agent 先把任务拆成多个后续可执行的 Codex worker 计划，而不是马上只交给一个 Codex 做完整实现。

当前保存的 worker 字段：

```text
sequence
role
stage
status
objective
allowed_paths
depends_on
worktree_path
thread_id
last_summary
```

数据库表：

```text
codex_worker_tasks
```

artifact：

```text
artifacts/<run_id>/worker-plan/worker-plan.json
artifacts/<run_id>/worker-plan/worker-plan.md
artifacts/<run_id>/worker-plan/manager-output.md
artifacts/<run_id>/worker-plan/manager.jsonl
artifacts/<run_id>/worker-plan/manager.stderr.log
```

真实 Codex 模式下，Manager 计划会调用：

```text
codex exec --json --output-last-message
```

要求 Codex 只输出 worker plan JSON。解析成功时，`source` 为：

```text
manager_codex
```

如果是 dry-run，或真实 Manager 输出无法解析，平台会使用保守 fallback 计划，常见角色包括：

```text
frontend_worker
backend_worker
data_worker
infra_docs_worker
integration_review_worker
```

中文工作台会在“流程进度”下面显示“Worker 计划”，包括每个 worker 的目标、阶段、依赖、允许路径和 thread id。

## 多 Codex Worker 分阶段执行

workflow 现在在 `prepare_worktree` 之后、build/test gate 之前执行：

```text
run_codex_worker_tasks
```

执行逻辑：

1. 从 `codex_worker_tasks` 读取 Manager 生成的 worker 计划。
2. 按 `depends_on` 计算执行层级。
3. 同一层级的 worker 使用线程池并行执行，最多同时 4 个。
4. 下一层级必须等待上一层级成功后才执行。
5. 每个 worker 独立调用一次 `codex exec`，并写回自己的状态、`thread_id`、最后摘要和 worktree 路径。
6. 所有 worker 完成后生成兼容旧页面的聚合 `implementation-output.md` 和 `implementation.jsonl`。
7. 如果任一 worker 失败，workflow 会标记失败，不继续进入 build/test gate。

每个 worker 的 artifact：

```text
artifacts/<run_id>/codex/workers/<sequence>-<role>/prompt.md
artifacts/<run_id>/codex/workers/<sequence>-<role>/output.md
artifacts/<run_id>/codex/workers/<sequence>-<role>/events.jsonl
artifacts/<run_id>/codex/workers/<sequence>-<role>/stderr.log
artifacts/<run_id>/codex/workers/<sequence>-<role>/session.json
```

聚合 artifact：

```text
artifacts/<run_id>/codex/implementation-output.md
artifacts/<run_id>/codex/implementation.jsonl
artifacts/<run_id>/codex/implementation.stderr.log
artifacts/<run_id>/codex/session.json
```

数据库记录：

```text
CodexCall.mode = worker_exec        # 单个真实 worker
CodexCall.mode = worker_exec_resume # 续用单个 worker thread
CodexCall.mode = worker_dry_run     # dry-run worker
CodexCall.mode = worker_pipeline    # 聚合记录
```

注意：当前多个 worker 仍然在同一个隔离 worktree 中执行。Manager 会给每个 worker 分配 `allowed_paths`，worker prompt 会要求只改自己的路径，不要覆盖其他 worker 的修改。下一阶段如果要进一步提高隔离性，可以改成“每个 worker 一个 worktree，最后由 integration worker 合并”。

## 单个 Worker 继续执行

每个真实 Codex worker 成功后都会保存自己的 `thread_id`。如果后续只想让其中一个 worker 继续补充、返工或解释结果，不需要重新跑整个 workflow，可以直接续用这个 worker 的会话。

中文工作台操作：

1. 打开 `http://127.0.0.1:8000/console`。
2. 选中已经执行过的 run。
3. 在“Worker 计划”里找到目标 worker。
4. 如果该 worker 有 `Thread ID` 且当前不在 `running`，页面会显示“继续”按钮。
5. 点击“继续”，输入本轮补充指令。

接口方式：

```bash
curl -fsS -X POST \
  http://127.0.0.1:8000/api/runs/<run_id>/workers/<worker_id>/continue \
  -H 'Content-Type: application/json' \
  -d '{"instruction":"继续完善这个 worker 负责的内容，并列出修改文件和验证证据。"}' \
  | uv run python -m json.tool
```

后端实际执行：

```text
codex exec resume <worker_thread_id>
```

续跑产物会写入：

```text
artifacts/<run_id>/codex/workers/<sequence>-<role>/continues/<continuation_id>/prompt.md
artifacts/<run_id>/codex/workers/<sequence>-<role>/continues/<continuation_id>/output.md
artifacts/<run_id>/codex/workers/<sequence>-<role>/continues/<continuation_id>/events.jsonl
artifacts/<run_id>/codex/workers/<sequence>-<role>/continues/<continuation_id>/stderr.log
artifacts/<run_id>/codex/workers/<sequence>-<role>/continues/<continuation_id>/session.json
```

数据库记录：

```text
CodexCall.mode = worker_continue_resume
WorkflowStep.name = worker_continue
Artifact.kind = worker_continue_log
```

限制：当前继续接口是同步接口，请求会一直等待 Codex 本轮完成后再返回。后续如果续跑任务较长，应改成后台 activity，并通过 SSE/WebSocket 把续跑过程实时推送到工作台。

## Codex 执行边界

`app/workflows/activities.py` 中的 `build_implementation_prompt()` 会根据需求生成传给 `codex exec` 的实现提示词。

当前规则：

- 所有任务都要求 Codex 只在隔离 worktree 内工作，不修改父项目目录。
- 所有任务都要求 Codex 尊重需求里的文件范围，并在最终回答里报告 changed files 和验证证据。
- 如果需求看起来是 README / Markdown / 文档类任务，提示词会明确要求只修改指定文档文件。
- README / 文档类任务不要求跑全量测试，只做 `git diff --check`、`git status --short` 和最终 diff 检查。
- 代码类任务仍要求运行相关的 targeted local tests，并给可能卡住的命令加短超时。

这次真实验证 run：

```text
Run ID: 4495975e-5c90-4900-ad43-e5eebe2ebd48
Status: completed
Changed files: README.md
Codex verification: git diff --check + git status --short
Full test suite: not run, because this was README-only
```

当前底层 `CommandRunner` 使用 `subprocess.Popen`，stdout/stderr 会在 `codex exec` 执行中持续写入 artifacts。工作台通过 SSE 轮询读取 JSONL 和 stderr，因此不需要等 Codex 退出后才能看到执行过程。

## 新增接口说明

### `GET /api/runs`

返回最近 run：

```bash
curl -s http://127.0.0.1:8000/api/runs | uv run python -m json.tool
```

### `GET /api/runs/{run_id}/summary`

返回工作台详情页使用的完整汇总：

```bash
curl -s http://127.0.0.1:8000/api/runs/<run_id>/summary | uv run python -m json.tool
```

核心字段：

```text
run                  原始 run 数据
status_label         中文状态
changed_files        Codex 修改文件
gate_summary         gate 总数、通过数、失败数
documents.spec       spec.md 内容
documents.plan       plan.md 内容
documents.review     review.md 内容
documents.acceptance_report  acceptance-report.md 内容
codex.output         implementation-output.md 内容
codex.stderr         implementation.stderr.log 内容
codex.jsonl_lines    implementation.jsonl 原始行
codex.session        Codex 会话模式、thread_id、续用来源、cwd、model、sandbox
paths.worktree_path  worktree 路径
paths.artifacts_dir  artifacts 路径
```

### `GET /api/runs/{run_id}/codex-log`

只读取 Codex 执行日志：

```bash
curl -s http://127.0.0.1:8000/api/runs/<run_id>/codex-log | uv run python -m json.tool
```

### `GET /api/runs/{run_id}/stream`

SSE 状态流，前端使用 `EventSource` 连接：

```text
event: run
data: {...任务汇总 JSON...}
```

当前实现是每 2 秒推送一次任务汇总，任务进入 `completed`、`failed`、`cancelled`、`temporal_start_failed` 后结束。

### 暂不接入

- Gitea / PR-Agent：放到下一阶段做 PR 审查与合并。
- Langfuse / Phoenix：放到下一阶段做 LLM trace 和评估。
- React Flow / Vite 大前端工程：第一版先用 FastAPI 静态页面降低部署复杂度，后续再升级。

## 部署方式

沿用现有启动方式：

```bash
cd /mnt/d/桌面/养虾一梯队/agentic-sdlc-platform
bash scripts/dev-start.sh
bash scripts/run-worker.sh --background
```

打开：

```text
http://127.0.0.1:8000/console
```

## 验证标准

- `/api/health` 返回正常。
- `/` 能打开中文工作台。
- 工作台能创建 run。
- 工作台能批准 spec。
- 工作台能显示步骤、gate、artifacts、Codex 输出。
- dry-run smoke test 仍然通过。

## 已验证结果

最近一次验证命令：

```bash
uv run pytest -q
uv run ruff check .
bash scripts/smoke-test.sh
```

结果：

```text
pytest: 17 passed
ruff: All checks passed
smoke test passed
run_id=81fa3811-b7fb-4da7-8d43-0e77f2b9abfd
```

同时验证：

```bash
curl -fsS http://127.0.0.1:8000/api/health
curl -fsS http://127.0.0.1:8000/console
curl -fsS http://127.0.0.1:8000/api/runs
curl -fsS http://127.0.0.1:8000/api/runs/<run_id>/stream
```

服务状态：

```text
FastAPI:     http://127.0.0.1:8000/console
Temporal UI: http://127.0.0.1:8233
Worker:      sdlc-task-queue
```

## 当前限制

- Codex 执行过程已改成 `subprocess.Popen` 逐行写入 artifacts JSONL / stderr；页面通过 SSE 读取这些文件并用 xterm.js 展示。
- 已新增 Chainlit 中文对话式控制台，入口见 `scripts/run-chainlit.sh`。
- 已新增 PR 审查草案 `artifacts/<run_id>/pr-review.md`，包含 Gitea PR title/body 和 PR-Agent 命令。
- 工作台第一版是原生 HTML/CSS/JS 静态页，还不是 React/Vite 工程。
- 页面现在展示 diff 摘要和 changed files，但还没有内置代码 diff viewer。
- 页面没有认证和权限控制，只适合本地开发环境。
- `CODEX_DRY_RUN` 仍由服务启动环境控制，页面暂不提供切换按钮。
- Gitea token 未配置时不会自动创建远端 PR；当前默认生成 PR 草案，避免误推送。

## 下一步建议

1. 将 JSONL 事件按类型拆成“思考摘要、工具调用、命令输出、文件修改、最终回答”。
2. 增加 diff viewer，直接在页面查看 worktree diff。
3. 增加“真实 Codex / dry-run”模式显示和启动前确认。
4. 配置 Gitea token 后，把 PR 草案接到显式 `create-pr` API/activity。
5. 把 PR-Agent 审查结果回写到 artifacts 和工作台。
