# 多 Codex Worker 与续跑配置流程

记录日期：2026-05-13

本文记录本次新增和验证的配置流程：把平台从“一个 Codex 执行完整实现”升级为“Manager Agent 拆分任务、多个 Codex Worker 分阶段执行、每个 Worker 保存独立会话，并且后续可以单独恢复某个 Worker 继续执行”。

适用项目目录：

```text
/mnt/d/桌面/养虾一梯队/agentic-sdlc-platform
```

Windows 对应路径：

```text
D:\桌面\养虾一梯队\agentic-sdlc-platform
```

## 一、部署后的能力

本次配置完成后，平台具备以下能力：

1. Manager Agent 会在 Plan 之后生成 Worker 计划。
2. Worker 计划会保存到数据库和 artifacts。
3. 多个 Codex Worker 会按依赖关系分阶段执行。
4. 同一阶段内的 Worker 可以并行执行，当前最多 4 个。
5. 每个 Worker 独立调用一次 `codex exec`。
6. 每个 Worker 都会保存自己的 `thread_id`。
7. 后续可以单独恢复某个 Worker 的会话继续执行。
8. 中文工作台可以显示 Worker 计划，并提供“继续”按钮。
9. 继续 Worker 时底层调用 `codex exec resume <thread_id>`。

## 二、核心架构变化

原始流程大致是：

```text
用户需求
-> 技术方案确认
-> Spec 确认
-> Plan
-> prepare_worktree
-> 单个 Codex implementation
-> build/test/review/deploy gate
-> report
```

现在流程变成：

```text
用户需求
-> 技术方案确认
-> Spec 确认
-> Plan
-> Manager Agent 生成 Worker 计划
-> prepare_worktree
-> 多 Codex Worker 分阶段执行
-> build/test/review/deploy gate
-> PR review draft
-> report
```

对应 Temporal workflow 关键 activity：

```text
generate_worker_plan
run_codex_worker_tasks
generate_pr_review_draft
```

单个 Worker 继续执行不走完整 Temporal workflow，而是通过 API 直接触发：

```text
POST /api/runs/{run_id}/workers/{worker_id}/continue
```

## 三、需要的运行前提

### 1. CLIProxyAPI 可用

当前真实 Codex 模式依赖本机已有 CLIProxyAPI：

```text
http://127.0.0.1:8417/management.html
```

脚本默认会尝试启动：

```text
D:\桌面\CLIProxyAPI-main\start-cli-proxy-api-main.bat
```

如果脚本无法自动启动，需要先在 Windows 上手动启动 CLIProxyAPI。

### 2. Codex CLI 配置

Codex CLI 会读取当前用户的：

```text
~/.codex/config.toml
```

当前要求它已经指向 CLIProxyAPI：

```text
http://127.0.0.1:8417/v1
```

平台本身不会在每次启动时重写这个文件，它只负责调用 `codex exec`。

### 3. 本地依赖

进入项目目录：

```bash
cd /mnt/d/桌面/养虾一梯队/agentic-sdlc-platform
```

同步依赖：

```bash
uv sync --extra dev
```

## 四、关键环境变量

真实 Codex 启动脚本会设置：

```bash
export CODEX_DRY_RUN=false
export CODEX_MODE="${CODEX_MODE:-exec}"
export CODEX_MODEL="${CODEX_MODEL:-gpt-5.4}"
export CODEX_SANDBOX="${CODEX_SANDBOX:-workspace-write}"
export CODEX_SESSION_MODE="${CODEX_SESSION_MODE:-resume}"
```

含义：

| 变量 | 作用 |
| --- | --- |
| `CODEX_DRY_RUN=false` | 真实调用 Codex，不再使用假执行 |
| `CODEX_MODE=exec` | 使用 `codex exec` 作为执行入口 |
| `CODEX_MODEL=gpt-5.4` | 传给 Codex CLI 的模型名 |
| `CODEX_SANDBOX=workspace-write` | Codex 在工作区可写 |
| `CODEX_SESSION_MODE=resume` | 优先复用历史 `thread_id` |

普通本地启动脚本默认更保守：

```bash
export CODEX_SESSION_MODE="${CODEX_SESSION_MODE:-fresh}"
```

所以要测试真实续跑能力，建议使用：

```bash
START_CHAINLIT=true bash scripts/start-with-proxy-codex.sh
```

## 五、启动流程

### 1. 停止旧服务

```bash
cd /mnt/d/桌面/养虾一梯队/agentic-sdlc-platform
bash scripts/dev-stop.sh
```

正常输出：

```text
Local stack stopped
```

### 2. 使用真实 Codex 模式启动

```bash
START_CHAINLIT=true bash scripts/start-with-proxy-codex.sh
```

这个脚本会做这些事：

1. 检查 `http://127.0.0.1:8417/management.html`。
2. 如果 CLIProxyAPI 不可访问，尝试调用 Windows bat 启动。
3. 设置 `CODEX_DRY_RUN=false`。
4. 设置 `CODEX_SESSION_MODE=resume`。
5. 启动 Temporal dev server。
6. 启动 FastAPI API。
7. 启动 Temporal Worker。
8. 如果 `START_CHAINLIT=true`，启动 Chainlit。

启动成功后会显示：

```text
Agentic SDLC Platform started with real Codex mode.
API:          http://127.0.0.1:8000/api/health
Console:      http://127.0.0.1:8000/console
Chainlit:     http://127.0.0.1:8501
Temporal UI: http://127.0.0.1:8233
CLIProxyAPI: http://127.0.0.1:8417/management.html
CODEX_MODEL=gpt-5.4
CODEX_SANDBOX=workspace-write
CODEX_SESSION_MODE=resume
```

### 3. 检查服务

```bash
curl -fsS http://127.0.0.1:8000/api/health
curl -fsS http://127.0.0.1:8000/console | rg '智能软件开发工作台|Worker 计划'
curl -fsS http://127.0.0.1:8501/project/settings >/dev/null && echo chainlit-ok
curl -fsS http://127.0.0.1:8233 >/dev/null && echo temporal-ui-ok
```

期望结果：

```text
{"status":"ok","service":"Agentic SDLC Platform"}
chainlit-ok
temporal-ui-ok
```

## 六、创建一个真实多 Worker 任务

打开中文工作台：

```text
http://127.0.0.1:8000/console
```

推荐操作流程：

1. 在“新建任务”输入需求。
2. 设置项目路径，例如：

```text
/mnt/d/桌面/养虾一梯队/agentic-sdlc-platform
```

3. Codex 会话模式选择“续用上次真实对话”或保持默认。
4. 点击创建任务。
5. 等待技术方案生成。
6. 审阅后批准技术方案。
7. 等待 Spec 生成。
8. 审阅后批准 Spec。
9. 等待 Manager Agent 生成 Worker 计划。
10. 查看“Worker 计划”区域。
11. 等待多 Worker 执行完成。

执行过程中可以观察：

```text
http://127.0.0.1:8000/console
http://127.0.0.1:8233
```

## 七、Worker 计划保存在哪里

Manager Agent 生成的计划会保存到 artifacts：

```text
artifacts/<run_id>/worker-plan/worker-plan.json
artifacts/<run_id>/worker-plan/worker-plan.md
artifacts/<run_id>/worker-plan/manager-output.md
artifacts/<run_id>/worker-plan/manager.jsonl
artifacts/<run_id>/worker-plan/manager.stderr.log
artifacts/<run_id>/worker-plan/manager-prompt.md
```

数据库表：

```text
codex_worker_tasks
```

Worker 字段：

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

中文工作台会显示：

```text
角色
阶段
目标
依赖
Thread ID
允许路径
继续按钮
```

## 八、多 Worker 如何执行

执行入口：

```text
run_codex_worker_tasks
```

执行规则：

1. 从数据库读取 `codex_worker_tasks`。
2. 按 `depends_on` 计算执行层级。
3. 同一层级最多 4 个 Worker 并行执行。
4. 每个 Worker 调用一次真实 `codex exec`。
5. 每个 Worker 的执行结果独立保存。
6. 任一 Worker 失败后，后续层级不再继续。
7. 所有 Worker 成功后进入 build/test/review/deploy gate。

每个 Worker 的 artifacts：

```text
artifacts/<run_id>/codex/workers/<sequence>-<role>/prompt.md
artifacts/<run_id>/codex/workers/<sequence>-<role>/output.md
artifacts/<run_id>/codex/workers/<sequence>-<role>/events.jsonl
artifacts/<run_id>/codex/workers/<sequence>-<role>/stderr.log
artifacts/<run_id>/codex/workers/<sequence>-<role>/session.json
```

聚合 artifacts：

```text
artifacts/<run_id>/codex/implementation-output.md
artifacts/<run_id>/codex/implementation.jsonl
artifacts/<run_id>/codex/implementation.stderr.log
artifacts/<run_id>/codex/session.json
```

数据库记录：

```text
CodexCall.mode = worker_exec
CodexCall.mode = worker_exec_resume
CodexCall.mode = worker_dry_run
CodexCall.mode = worker_pipeline
```

## 九、如何查看 Worker ID 和 Thread ID

通过 API：

```bash
run_id=<你的_run_id>
curl -fsS "http://127.0.0.1:8000/api/runs/$run_id/summary" > ".runtime/$run_id-summary.json"

uv run python - <<'PY'
import json
from pathlib import Path

files = sorted(Path(".runtime").glob("*-summary.json"))
data = json.loads(files[-1].read_text(encoding="utf-8"))
for worker in data.get("worker_tasks", []):
    print(worker["id"], worker["sequence"], worker["role"], worker["status"], worker.get("thread_id"))
PY
```

输出示例：

```text
561538e4-8778-415d-8068-dc945c725203 1 frontend_worker succeeded 019e204d-ca5b-7e00-8ec0-5941ea6174d8
03602baf-79a5-4d96-aa36-a04a48f9df5f 2 backend_worker succeeded 019e204d-cb48-7aa3-9823-b2da71f53cb1
23a2dfaa-eb0f-4ab4-9ceb-49ec51dd1b53 3 infra_docs_worker succeeded 019e204d-cc4b-7731-a4c3-9191a4b9739a
39b036db-74d6-4bb6-9e43-934d28465f22 4 integration_review_worker succeeded 019e2056-e9f5-7ac1-815b-58b3ae52b09e
```

## 十、单个 Worker 继续执行

### 方式一：中文工作台

1. 打开：

```text
http://127.0.0.1:8000/console
```

2. 选中一个已有 run。
3. 找到“Worker 计划”。
4. 找到目标 Worker。
5. 如果该 Worker 有 `Thread ID`，并且状态不是 `running`，会看到“继续”按钮。
6. 点击“继续”。
7. 输入本轮补充指令。
8. 等待 API 返回后，页面会刷新 Worker 状态和摘要。

### 方式二：API

```bash
run_id=<你的_run_id>
worker_id=<你的_worker_id>

curl -fsS -X POST \
  "http://127.0.0.1:8000/api/runs/$run_id/workers/$worker_id/continue" \
  -H 'Content-Type: application/json' \
  -d '{"instruction":"继续完善这个 worker 负责的内容，并列出修改文件和验证证据。"}' \
  | uv run python -m json.tool
```

后端真实调用：

```text
codex exec resume <worker_thread_id>
```

注意：`codex exec resume` 当前不支持 `-C/--cd` 参数。平台通过 `subprocess` 的 `cwd` 把命令运行在原 worktree 下，保证对话上下文和代码现场一致。

## 十一、Worker 继续执行产物

每一次继续执行都会生成一个新的 `continuation_id`。

保存位置：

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

`session.json` 会记录：

```json
{
  "mode": "resume",
  "thread_id": "当前 worker thread id",
  "resumed_from_thread_id": "续用来源 thread id",
  "cwd": "原 worktree 路径",
  "role": "worker 角色",
  "continuation_id": "本次续跑 id",
  "model": "gpt-5.4",
  "sandbox": "workspace-write"
}
```

## 十二、本次真实验证记录

真实多 Worker run：

```text
Run ID: ade43a45-5dde-4e37-85b4-faa68223c8f3
Status: completed
Gate: 4 passed, 0 failed
```

Worker 结果：

```text
frontend_worker: succeeded
thread_id: 019e204d-ca5b-7e00-8ec0-5941ea6174d8

backend_worker: succeeded
thread_id: 019e204d-cb48-7aa3-9823-b2da71f53cb1

infra_docs_worker: succeeded
thread_id: 019e204d-cc4b-7731-a4c3-9191a4b9739a

integration_review_worker: succeeded
thread_id: 019e2056-e9f5-7ac1-815b-58b3ae52b09e
```

真实续跑验证：

```text
Run ID: ade43a45-5dde-4e37-85b4-faa68223c8f3
Worker: infra_docs_worker
Worker ID: 23a2dfaa-eb0f-4ab4-9ceb-49ec51dd1b53
Thread ID: 019e204d-cc4b-7731-a4c3-9191a4b9739a
Continuation ID: f5672ae7-fc40-4153-b481-bce1522448a7
Status: succeeded
Changed files: docs/multi-worker-real-test/ops.md
```

对应 worktree：

```text
worktrees/ade43a45-codex-worker-docs-multi-worker-real-test
```

## 十三、涉及的主要文件

### Workflow

```text
app/workflows/sdlc_workflow.py
```

作用：

- 在 `generate_plan` 后调用 `generate_worker_plan`。
- 在 `prepare_worktree` 后调用 `run_codex_worker_tasks`。
- 在 gate 后调用 `generate_pr_review_draft`。

### Activity 实现

```text
app/workflows/activities.py
```

作用：

- `generate_worker_plan()`：Manager Agent 生成 Worker 计划。
- `run_codex_worker_tasks()`：按依赖层级执行多个 Codex Worker。
- `continue_codex_worker_task()`：恢复单个 Worker 的 Codex 会话继续执行。
- `build_worker_continuation_prompt()`：生成续跑提示词。

### Worker 计划逻辑

```text
app/workflows/worker_plan.py
```

作用：

- 构造 Manager Agent prompt。
- 解析 Manager Agent 输出。
- fallback 生成保守 Worker 计划。
- 根据 `depends_on` 计算执行层级。

### Worker 注册

```text
app/workflows/worker.py
```

作用：

- 把 `generate_worker_plan`、`run_codex_worker_tasks` 等 activity 注册给 Temporal worker。

### API

```text
app/api/runs.py
```

作用：

- `GET /api/runs/{run_id}/summary` 返回 Worker 计划。
- `POST /api/runs/{run_id}/workers/{worker_id}/continue` 触发单个 Worker 续跑。

### 中文工作台

```text
app/ui/index.html
app/ui/app.js
app/ui/styles.css
```

作用：

- 展示 Worker 计划。
- 展示每个 Worker 的 `Thread ID`。
- 为可续跑 Worker 显示“继续”按钮。
- 调用继续 Worker API。

### 启动脚本

```text
scripts/start-with-proxy-codex.sh
```

作用：

- 检查 CLIProxyAPI。
- 设置真实 Codex 环境变量。
- 启动 API、Temporal、Worker、可选 Chainlit。

### 测试

```text
tests/test_worker_plan.py
tests/test_worker_continue.py
tests/test_sdlc_workflow.py
```

作用：

- 验证 Worker 计划生成。
- 验证多 Worker 执行。
- 验证 Worker thread id 写回。
- 验证单个 Worker 续跑。
- 验证 workflow 中 activity 顺序。

## 十四、验证命令

专项验证：

```bash
uv run pytest tests/test_worker_continue.py -q
```

期望：

```text
3 passed
```

代码风格检查：

```bash
uv run ruff check .
```

期望：

```text
All checks passed!
```

全量测试：

```bash
uv run pytest -q
```

本次已验证结果：

```text
65 passed
```

## 十五、常见问题

### 1. 页面没有“继续”按钮

常见原因：

- Worker 还没有 `thread_id`。
- Worker 正在 `running`。
- 任务使用的是 dry-run，未产生真实 Codex thread。
- Worker 执行失败且没有成功记录会话。

检查方式：

```bash
curl -fsS "http://127.0.0.1:8000/api/runs/<run_id>/summary" | uv run python -m json.tool
```

查看：

```text
worker_tasks[].thread_id
worker_tasks[].status
```

### 2. CLIProxyAPI 不可访问

检查：

```bash
curl -fsS http://127.0.0.1:8417/management.html >/dev/null && echo proxy-ok
```

如果失败，在 Windows 上启动：

```text
D:\桌面\CLIProxyAPI-main\start-cli-proxy-api-main.bat
```

### 3. Worker 不执行任务

检查 Worker 日志：

```bash
tail -n 120 artifacts/dev-worker.log
```

检查进程：

```bash
ps -ef | rg 'app.workflows.worker|temporal|uvicorn|chainlit'
```

### 4. 继续 Worker 很久没有返回

当前继续接口是同步接口。请求会一直等 Codex 本轮执行结束后才返回。

排查路径：

```text
artifacts/<run_id>/codex/workers/<sequence>-<role>/continues/<continuation_id>/events.jsonl
artifacts/<run_id>/codex/workers/<sequence>-<role>/continues/<continuation_id>/stderr.log
```

后续优化方向：

```text
把 continue_worker 改为后台 activity，并通过 SSE/WebSocket 推送续跑日志。
```

### 5. 多个 Git 进程是否正常

正常。多 Worker 执行时会出现多个 Git 相关进程，来源包括：

- Codex worker 读取 git 状态和 diff。
- 平台检查 worktree 状态。
- VS Code 或其他 Git 工具扫描仓库。
- Windows Git 与 WSL Git 同时参与路径访问。

这不表示手工启动了多个 Git 项目。

## 十六、当前限制

1. 多个 Worker 当前仍然写入同一个隔离 worktree。
2. Worker 之间主要通过 `allowed_paths` 和 prompt 约束边界。
3. 还没有做到每个 Worker 一个独立 worktree 再自动合并。
4. 单个 Worker 继续执行当前是同步 API，不是 Temporal 后台任务。
5. Worker 继续执行的实时日志还没有单独接入 xterm/SSE。
6. 真实 PR 创建、Gitea 深度接入、PR-Agent 自动审查仍属于后续阶段。
7. build/test gate 已有流程位置，但还需要继续增强为项目级真实命令配置。

## 十七、建议下一阶段

推荐下一步按这个顺序推进：

1. 把单个 Worker 继续执行改为后台任务。
2. 给继续执行接入 SSE/WebSocket 日志。
3. 每个 Worker 使用独立 worktree。
4. 增加 integration worker 的自动合并策略。
5. 增加项目级 build/test 配置文件。
6. 接入 Gitea 创建真实 PR。
7. 接入 PR-Agent 做自动审查。
8. 失败后按失败 Worker 自动生成返工任务。
