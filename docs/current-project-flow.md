# 当前项目完整流程记录

更新时间：2026-05-17  
项目目录：`/mnt/d/桌面/养虾一梯队/agentic-sdlc-platform`  
Windows 路径：`D:\桌面\养虾一梯队\agentic-sdlc-platform`

## 1. 项目定位

当前项目不是一个普通网页项目，而是一个“智能软件开发工作台”。它的目标是把你提出的软件需求，经过需求确认、技术方案确认、Spec 确认、多 Codex worker 执行、构建测试、审查和结果反馈，变成一套可追踪、可继续、可审查的代码交付流程。

核心能力：

- 通过中文对话收集和确认需求。
- 用 Codex 作为需求顾问和技术顾问。
- 由 Temporal 控制整个软件开发流程。
- 由 Manager Agent 拆分多个 Codex worker。
- 每个 Codex worker 执行明确职责和允许路径。
- 用 Git / worktree 隔离改动和追踪结果。
- 用 build/test/review/deploy gate 检查质量。
- 用产品验收 gate 检查关键交付物是否真实存在，避免未闭环项目被标记为完成。
- 把 spec、plan、worker 日志、结果报告保存到 artifacts。
- 通过平台 API 和 Chainlit 控制台查看历史、日志、状态和结果。

## 2. 当前技术栈

| 模块 | 当前选择 | 作用 |
| --- | --- | --- |
| 控制流 | Temporal | 调度任务、等待批准、执行 activity、记录近期 workflow history |
| 对话控制台 | Chainlit | 中文对话式入口，用于需求顾问、技术顾问、批准和查看状态 |
| 平台 API | FastAPI | 提供任务创建、状态查询、批准、日志、artifacts 查询接口 |
| 智能执行 | Codex CLI / `codex exec` | 执行需求分析、技术顾问、worker 写代码 |
| 多 worker 拆分 | Manager Agent | 把任务拆成多个 Codex worker，并生成依赖关系 |
| 流程路由 | LangGraph 相关模块 | 辅助状态/路由，后续可继续深化 |
| 数据库 | SQLite local / Postgres docker | 保存 runs、steps、worker 状态、artifacts 元数据等 |
| 代码隔离 | Git worktree | 每个任务或 worker 在独立工作区修改，避免污染主项目 |
| 质量检查 | build/test/review/deploy gates | 检查构建、测试、审查和部署前状态 |
| 产品验收 | acceptance gate | 检查需求里的关键交付物是否存在，例如管理后台、小程序 API client、OpenAPI 业务接口 |
| PR 能力 | Gitea / PR review 预留 | 后续把任务改动变成可审查 PR |

## 3. 主要入口

| 入口 | 地址或命令 | 用途 |
| --- | --- | --- |
| Chainlit 中文控制台 | `http://127.0.0.1:8501` | 推荐主入口：对话、历史、状态、批准、日志 |
| 平台控制台 | `http://127.0.0.1:8000/console` | 浏览器控制台，用于平台状态和运行查看 |
| 平台 API 健康检查 | `http://127.0.0.1:8000/api/health` | 检查 FastAPI 是否正常 |
| 平台任务列表 API | `http://127.0.0.1:8000/api/runs?limit=20` | 查看平台保存的任务历史 |
| 单任务 API | `http://127.0.0.1:8000/api/runs/<run_id>` | 查看指定任务详情 |
| Temporal UI | `http://127.0.0.1:8233` | 查看近期 workflow 执行时间线 |
| CLIProxyAPI 管理页 | `http://127.0.0.1:8417/management.html` | 查看你的代理 Codex 账号状态 |

注意：Temporal UI 不是长期历史入口。Temporal 当前 retention 已改成 14 天，即 `336h`。超过保留时间的 workflow history 会被 Temporal 清理；长期历史应以平台数据库和 artifacts 为准。

## 4. 启动方式

### 4.1 标准本地启动

```bash
cd /mnt/d/桌面/养虾一梯队/agentic-sdlc-platform
bash scripts/dev-start.sh
bash scripts/run-worker.sh --background
bash scripts/check-stack.sh --require-worker
```

如需 Chainlit 中文控制台：

```bash
bash scripts/run-chainlit.sh --background
bash scripts/check-stack.sh --require-worker --require-chainlit
```

### 4.2 使用代理 Codex 账号启动

你当前希望走 `D:\桌面\CLIProxyAPI-main` 里的代理 Codex 账号，推荐用：

```bash
cd /mnt/d/桌面/养虾一梯队/agentic-sdlc-platform
START_CHAINLIT=true bash scripts/start-with-proxy-codex.sh
```

这条路径会：

- 检查 CLIProxyAPI 是否可访问。
- 启动 Temporal。
- 启动 FastAPI。
- 启动 Worker。
- 可选启动 Chainlit。
- 设置真实 Codex 模式。
- 执行健康检查。

### 4.3 当前关键运行配置

本地运行时会写入：

```bash
.runtime/runtime.env
```

当前重要配置：

```bash
DATABASE_URL=sqlite+pysqlite:///<project>/.runtime/agentic_sdlc.db
TEMPORAL_ADDRESS=127.0.0.1:7233
TEMPORAL_UI_URL=http://127.0.0.1:8233
TEMPORAL_RETENTION=336h
START_TEMPORAL_WORKFLOWS=true
CODEX_PROVIDER=sub2api
CODEX_MODE=exec
CODEX_MODEL=gpt-5.4-fast
CODEX_SERVICE_TIER=fast
CODEX_DRY_RUN=false
CODEX_SESSION_MODE=resume
```

`CODEX_DRY_RUN=false` 表示会真实调用 Codex，而不是模拟。
当前默认会先从 `D:\桌面\服务器.md` 读取 Sub2API 的 `OpenAI 兼容 API` 和 `一个api的密钥`，生成 `.runtime/codex-sub2api/config.toml`，然后通过独立 `CODEX_HOME` 调用 `codex exec`。这样可以避开旧的本机 ChatGPT refresh token 失效问题。

## 5. 服务组件分工

### 5.1 FastAPI

位置：

```text
app/main.py
app/api/
```

作用：

- 创建 run。
- 查询 run 状态。
- 接收批准技术方案 / 批准 Spec。
- 查询日志、artifacts、worker 进度。
- 对接 Temporal client。
- 给 Chainlit 和浏览器控制台提供后端接口。

### 5.2 Chainlit 控制台

位置：

```text
app/chainlit_app.py
app/chainlit_console.py
app/ui/chainlit_console_*.py
```

作用：

- 提供中文对话界面。
- 支持“最近任务”“状态”“日志”“技术顾问”“批准技术”“批准 Spec”等快捷动作。
- 调用 Codex 需求顾问分析用户想法。
- 保存和恢复对话历史。
- 点击历史任务后切换当前任务。

### 5.3 Temporal

位置：

```text
app/workflows/sdlc_workflow.py
app/workflows/worker.py
app/workflows/activities.py
```

作用：

- 控制任务阶段。
- 等待人工批准。
- 执行生成技术方案、Spec、Plan、Worker Plan、Codex worker、gate、报告等 activity。
- 近期 history 可在 Temporal UI 查看。

2026-05-17 已补强闭环机制：worker 阻塞、真实构建测试失败、产品验收失败都会使 workflow 失败，不再进入 `archive_run` 标记完成。详细记录见 [闭环 Gate 修复记录](./closed-loop-gate-hardening.md)。

当前本地 Temporal 数据库：

```text
.runtime/temporal.db
```

### 5.4 Codex Runner

位置：

```text
app/runners/codex_exec.py
app/runners/codex_log_parser.py
```

作用：

- 调用 `codex exec` 或 resume 模式。
- 记录 JSONL 事件。
- 记录 stderr。
- 保存 thread_id。
- 为需求顾问、技术顾问和 worker 复用上下文。

### 5.5 Git / Worktree

位置：

```text
app/runners/git_worktree.py
worktrees/
```

作用：

- 判断项目当前改动。
- 隔离 Codex 的改动。
- 支持多个 worker 分支或工作区。
- 生成 diff 和改动文件清单。
- 后续支持 Gitea PR。

Git 不是业务功能，而是自动写代码平台必须依赖的版本控制工具。它用来回答“改了什么、谁改的、能不能合并、是否冲突、是否可以继续执行”等问题。

## 6. 从输入需求到完成任务的完整流程

### 阶段 0：用户输入想法

入口：

```text
http://127.0.0.1:8501
```

你可以直接输入：

```text
我想做一个家教平台微信小程序。
```

系统不会马上写代码，而是先进入需求顾问阶段。

### 阶段 1：Codex 需求顾问确认

执行者：Codex 需求顾问  
作用：

- 理解你的原始想法。
- 追问关键问题。
- 给技术和产品方向建议。
- 整理成“需求确认稿”。

典型输出包括：

- 用户原始需求。
- 需求草稿。
- 需要你确认的问题。
- 建议技术方向。
- 创建前检查。

当你确认方向后，输入：

```text
创建这个任务
```

此时才会正式创建平台 run。

### 阶段 2：创建 run

执行者：FastAPI + Temporal  
核心记录：

- `run_id`
- `temporal_workflow_id`
- `requirement`
- `project_path`
- `status`
- `steps`
- `artifacts`
- `worker_tasks`

可通过 API 查看：

```bash
curl -fsS http://127.0.0.1:8000/api/runs?limit=20
curl -fsS http://127.0.0.1:8000/api/runs/<run_id>
```

### 阶段 3：生成技术方案

Temporal activity：

```text
generate_technical_decisions
```

状态：

```text
technical_review
```

作用：

- 生成技术选型。
- 说明前端、后端、数据库、部署、权限、Docker、多租户等方案。
- 等待你批准。

你可以在控制台输入：

```text
技术顾问 <你的问题>
```

例如：

```text
技术顾问 这个项目后端应该用 FastAPI 还是 Spring Boot？
```

批准后输入：

```text
批准技术
```

### 阶段 4：生成 Spec 并等待批准

Temporal activity：

```text
generate_spec
```

状态：

```text
spec_waiting
```

作用：

- 把需求变成更明确的软件规格说明。
- 明确范围、功能、验收条件。
- 写入 artifacts。

查看 Spec：

```text
查看 Spec
```

批准后输入：

```text
批准
```

只有 Spec 批准后，系统才会进入真正开发执行。

### 阶段 5：生成实现计划

Temporal activity：

```text
generate_plan
```

状态：

```text
planning
```

作用：

- 生成实现计划。
- 说明如何准备 worktree、如何调用 Codex、如何检查结果。
- 保存 `plan.md`。

典型路径：

```text
artifacts/<run_id>/plan.md
```

### 阶段 6：Manager Agent 拆分 worker

Temporal activity：

```text
generate_worker_plan
```

执行者：Manager Agent / Codex  
作用：

- 根据需求、技术方案、Spec、Plan 拆出多个 worker。
- 每个 worker 有角色、目标、允许路径、依赖关系。
- 保存 worker plan。

典型 worker：

- `data_worker`
- `backend_worker`
- `frontend_worker`
- `infra_docs_worker`
- `integration_review_worker`

典型文件：

```text
artifacts/<run_id>/worker-plan/worker-plan.md
artifacts/<run_id>/worker-plan/worker-plan.json
```

### 阶段 7：准备 Git worktree

Temporal activity：

```text
prepare_worktree
```

作用：

- 创建隔离工作区。
- 创建任务分支。
- 避免 Codex 直接污染主目录。
- 为后续 diff、review、PR 做准备。

典型路径：

```text
worktrees/<run_id>-<slug>
```

如果任务目标就是优化当前平台项目，也可能直接在当前项目路径执行。

### 阶段 8：多个 Codex worker 执行

Temporal activity：

```text
run_codex_worker_task
```

执行方式：

- Manager 先给出 worker 依赖关系。
- 没有依赖冲突的 worker 可以同层并行执行。
- 后置 worker 会等待前置 worker 完成。

每个 worker 会保存：

```text
artifacts/<run_id>/codex/workers/<sequence>-<role>/prompt.md
artifacts/<run_id>/codex/workers/<sequence>-<role>/events.jsonl
artifacts/<run_id>/codex/workers/<sequence>-<role>/stderr.log
artifacts/<run_id>/codex/workers/<sequence>-<role>/output.md
artifacts/<run_id>/codex/workers/<sequence>-<role>/session.json
```

其中：

- `prompt.md`：分配给 worker 的任务。
- `events.jsonl`：Codex 执行过程事件。
- `stderr.log`：Codex 错误和警告。
- `output.md`：worker 最终回答。
- `session.json`：thread_id、resume 信息等。

如果某个 worker 失败，系统会把 run 标记为失败，并保留失败日志。

### 阶段 9：汇总 worker 结果

Temporal activity：

```text
finalize_codex_worker_tasks
```

作用：

- 汇总各 worker 结果。
- 判断是否有 worker 失败。
- 写入 worker 执行层级和改动摘要。
- 供后续 gate 使用。

如果存在失败 worker，工作流会进入 failed。

### 阶段 10：执行质量 gate

依次执行：

```text
run_build_gate
run_test_gate
run_review_gate
run_deploy_gate
```

作用：

- build gate：检查是否能构建。
- test gate：检查测试是否通过。
- review gate：生成审查证据，后续可接 PR-Agent。
- deploy gate：做部署前检查。

典型日志：

```text
artifacts/<run_id>/logs/build-gate.log
artifacts/<run_id>/logs/test-gate.log
artifacts/<run_id>/logs/deploy-gate.log
```

### 阶段 11：生成 PR 审查草稿

Temporal activity：

```text
generate_pr_review_draft
```

典型文件：

```text
artifacts/<run_id>/pr-review.md
```

作用：

- 汇总改动文件。
- 汇总 gate 结果。
- 为后续 Gitea PR / PR-Agent 自动审查准备材料。

### 阶段 12：生成验收报告

Temporal activity：

```text
generate_acceptance_report
```

典型文件：

```text
artifacts/<run_id>/acceptance-report.md
```

作用：

- 告诉你任务完成了什么。
- 改了哪些文件。
- gate 是否通过。
- 是否建议合并。
- 后续应该做什么。

### 阶段 13：归档任务

Temporal activity：

```text
archive_run
```

最终状态：

```text
completed
```

归档后，平台 API 和 artifacts 会继续保存任务结果。Temporal UI 只保留 14 天内的 workflow history。

## 7. 当前工作流步骤说明

| 步骤 | 执行者 | 是否 Codex | 作用 |
| --- | --- | --- | --- |
| `intake` | 平台 | 否 | 接收任务请求，创建运行记录 |
| `technical_decisions_generation` | 技术确认智能体 | 是 | 生成技术确认方案 |
| `technical_review` | 人工确认 | 否 | 等待你批准技术方案 |
| `spec_generation` | 平台 | 否 | 生成 Spec 文档 |
| `spec_waiting` | 人工确认 | 否 | 等待你批准 Spec |
| `planning` | 平台 | 否 | 进入计划阶段 |
| `plan_generation` | 平台 | 否 | 生成实现计划 |
| `worker_plan_generation` | Manager Agent | 是 | 拆分多个 Codex worker |
| `prepare_worktree` | 平台 | 否 | 准备 Git worktree |
| `worker_implementation` | 多个 Codex worker | 是 | 分阶段/并行执行 worker |
| `build_gate` | Gate | 否 | 构建检查 |
| `test_gate` | Gate | 否 | 测试检查 |
| `review_gate` | Gate | 否 | 审查检查 |
| `deploy_gate` | Gate | 否 | 部署前检查 |
| `pr_review_draft` | 平台 | 否 | 生成 PR 审查草稿 |
| `acceptance_report` | 平台 | 否 | 生成最终结果反馈 |
| `archive` | 平台 | 否 | 归档并标记完成 |
| `failed` | 平台 | 否 | 记录失败原因 |
| `cancelled` | 平台 | 否 | 任务取消 |

## 8. 历史记录应该在哪里看

### 8.1 不建议把 Temporal UI 当长期历史

Temporal UI 用于看近期 workflow 事件，当前保留时间是：

```text
336h = 14 天
```

之前 24 小时保留期内已被清理的 workflow history 无法恢复到 Temporal UI，除非有旧的 `.runtime/temporal.db` 备份。

### 8.2 平台历史主入口

平台数据库仍保存 run 记录：

```bash
curl -fsS "http://127.0.0.1:8000/api/runs?limit=20"
```

指定 run：

```bash
curl -fsS "http://127.0.0.1:8000/api/runs/<run_id>"
```

### 8.3 artifacts 长期结果

每个任务结果在：

```text
artifacts/<run_id>/
```

常见内容：

```text
spec.md
plan.md
technical-decisions.md
worker-plan/
codex/
logs/
review.md
pr-review.md
acceptance-report.md
```

## 9. 为什么需要 Git

这个平台的目标是自动写代码，所以必须用 Git 判断代码状态。

Git 用于：

- 检查任务前项目是否已有改动。
- 区分用户原有改动和 Codex 新改动。
- 生成改动文件清单。
- 生成 diff。
- 支持 Git worktree 隔离多个 Codex worker。
- 支持任务失败后继续执行或重试。
- 后续接入 Gitea PR、PR-Agent 审查和合并。

所以 Git 不是多余进程，而是自动软件开发流程的基础工具。真正需要优化的是避免 Git 扫描无关大目录，例如：

```text
artifacts/
worktrees/
.runtime/
node_modules/
.venv/
```

这些目录应放进 `.gitignore`，减少 Codex 和 Git 的扫描成本。

## 10. Codex 上下文和重复调用

当前系统支持两种思路：

- fresh：每次新建 Codex 会话。
- resume：优先续用同一项目上一轮真实 Codex `thread_id`。

配置：

```bash
CODEX_SESSION_MODE=resume
```

保存位置：

```text
artifacts/<run_id>/codex/session.json
artifacts/<run_id>/codex/workers/<worker>/session.json
```

使用 resume 的目的：

- 让 Codex 能接着上一次上下文继续。
- 支持失败 worker 继续执行。
- 支持技术顾问围绕同一个任务反复讨论。

需要注意：

- Codex 的长期上下文不是无限的。
- 大任务仍应依赖 `spec.md`、`worker-plan.md`、`artifacts` 和 Git diff，而不是只依赖模型记忆。
- 未来应把“任务摘要 + 关键文件 + 上次结果 + 失败原因”作为续跑 prompt，而不是只靠 thread_id。

## 11. 常见命令

### 11.1 检查服务

```bash
cd /mnt/d/桌面/养虾一梯队/agentic-sdlc-platform
bash scripts/check-stack.sh --require-worker --require-chainlit
```

### 11.2 查看当前监听端口

```bash
ss -ltnp | rg ':7233|:8233|:8000|:8501|:8417'
```

### 11.3 查看最近任务

```bash
curl -fsS "http://127.0.0.1:8000/api/runs?limit=20" | uv run python -m json.tool
```

### 11.4 查看指定任务

```bash
run_id=<你的run_id>
curl -fsS "http://127.0.0.1:8000/api/runs/$run_id" | uv run python -m json.tool
```

### 11.5 查看 worker 日志

```bash
run_id=<你的run_id>
find "artifacts/$run_id/codex/workers" -maxdepth 2 -type f | sort
```

### 11.6 跟踪某个 worker JSONL

```bash
run_id=<你的run_id>
tail -f "artifacts/$run_id/codex/workers/03-frontend_worker/events.jsonl"
```

### 11.7 查看 Codex 错误

```bash
run_id=<你的run_id>
tail -n 120 "artifacts/$run_id/codex/workers/03-frontend_worker/stderr.log"
```

### 11.8 查看 Temporal retention

```bash
.runtime/bin/temporal operator namespace describe default \
  --address 127.0.0.1:7233 | rg 'WorkflowExecutionRetentionTtl'
```

当前应为：

```text
Config.WorkflowExecutionRetentionTtl  336h0m0s
```

## 12. 当前已知问题

### 12.1 Temporal 旧历史不可恢复

之前 Temporal 默认保留 24 小时，超过时间的 workflow history 已经被清理。现在已改成 14 天，但不能恢复已清理的 Temporal UI 记录。

保留的数据：

- 平台 runs 数据库记录。
- artifacts 文件。
- Codex JSONL。
- worker stderr。
- spec、plan、report。

丢失的数据：

- Temporal UI 中被清理的原始事件时间线。

### 12.2 控制台历史还需要继续完善

当前平台 API 能查历史，但用户体验上还需要强化：

- 左侧历史任务列表。
- 点击历史直接恢复对话。
- 搜索历史任务。
- 显示每个 worker 状态。
- 失败任务提供“继续执行”按钮。
- 完成任务提供“查看结果”按钮。

### 12.3 多 Codex 进程需要管控

当前可能出现多个 Codex / Git 进程同时运行。原因包括：

- 多个 Codex worker 并行。
- Codex 需求顾问和技术顾问调用。
- 旧 Codex 会话未关闭。
- Git 扫描大目录。

后续应增加：

- 最大并发 worker 数。
- 旧 Codex 会话清理。
- worker 超时和取消。
- Git 扫描排除策略。

### 12.4 失败恢复还不够完整

目前失败后可以看到日志，但还需要产品化：

- 继续某个 worker。
- 重新执行某个 worker。
- 跳过某个 worker。
- 让技术顾问分析失败。
- 把失败原因自动转成可执行修复任务。

## 13. 后续建设优先级

### P0：平台自己的历史任务页

目标：

- 不再依赖 Temporal UI 找历史。
- 以平台 runs 数据库和 artifacts 为准。
- 左侧显示历史任务。
- 点击任务恢复状态、日志、结果和对话。

### P0：Codex worker 可视化

目标：

- 每个 worker 单独显示。
- 显示角色、目标、允许路径、依赖、状态、thread_id、最近事件。
- 支持查看 worker 日志。
- 支持失败后继续执行。

### P0：失败恢复

目标：

- 失败原因可读。
- 有“继续执行”“重新执行”“查看日志”“问技术顾问”按钮。
- 失败 worker 不应导致整个项目成果不可用。

### P1：真实 build/test/review gate

目标：

- 根据项目类型自动选择构建命令。
- 保存 gate 日志。
- gate 失败后给 Codex 返工。
- 最终结果能说明质量是否达标。

### P1：结果反馈

目标：

- 完成后自动告诉你做了什么。
- 改了哪些文件。
- 每个 Codex worker 完成了什么。
- 测试是否通过。
- 是否建议合并。
- 下一步建议是什么。

### P2：Gitea + PR-Agent

目标：

- 每次任务生成分支。
- 自动创建 PR。
- 自动审查 PR。
- 支持在控制台合并或退回修改。

### P2：生产化

目标：

- Postgres 主路径。
- 登录和权限。
- 多项目管理。
- Docker 一键启动。
- artifacts 备份。
- 长期审计日志。

## 14. 推荐使用方式

日常使用建议：

1. 打开 Chainlit 控制台：`http://127.0.0.1:8501`
2. 输入你的项目想法。
3. 等 Codex 需求顾问追问和整理。
4. 确认后输入：`创建这个任务`
5. 查看技术方案。
6. 有疑问输入：`技术顾问 <问题>`
7. 确认后输入：`批准技术`
8. 查看 Spec。
9. 确认后输入：`批准`
10. 查看 worker 执行。
11. 如果失败，输入：`日志` 或查看 worker 日志。
12. 完成后查看结果反馈和 artifacts。

不推荐把 Temporal UI 当主操作界面。Temporal UI 用于底层排障；真正的用户工作流应在 Chainlit 控制台和平台控制台完成。

## 15. 一句话总结

当前项目的核心流程是：

```text
用户想法
→ Codex 需求顾问确认
→ 创建 run
→ Codex 技术方案
→ 人工批准技术
→ Spec
→ 人工批准 Spec
→ Plan
→ Manager 拆多个 Codex worker
→ Git worktree 隔离执行
→ 多 Codex worker 分工写代码
→ build/test/review/deploy gate
→ PR 审查草稿
→ 验收报告
→ artifacts 和平台历史归档
```

这个系统下一步最关键的建设方向是：把用户主界面从 Temporal UI 转回自己的中文控制台，让“历史、worker、日志、失败继续、结果反馈”都在自己的平台里完成。
