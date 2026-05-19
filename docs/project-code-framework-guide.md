# Agentic SDLC Platform 项目框架与核心代码讲解

整理时间：2026-05-18  
项目目录：`/mnt/d/桌面/养虾一梯队/agentic-sdlc-platform`  
Windows 路径：`D:\桌面\养虾一梯队\agentic-sdlc-platform`

## 1. 项目一句话定位

`agentic-sdlc-platform` 是一个“AI 软件开发生命周期平台”。它把用户的一句中文需求，经过需求澄清、技术方案审批、Spec 审批、实现计划、多 Codex Worker 执行、构建测试、产品验收、部署审批和结果归档，变成一套可追踪、可续跑、可审计的软件交付流程。

它不是一个普通网页项目，也不是一个单纯调用大模型的脚本。它的核心是：

```text
FastAPI 接口层
+ Chainlit 中文对话层
+ Temporal 工作流编排层
+ Codex CLI 智能执行层
+ Git worktree 代码隔离层
+ SQLAlchemy 数据记录层
+ artifacts 产物留痕层
+ build/test/review/acceptance/deploy gate 闭环检查层
```

可以对外这样介绍：

> 这是一个用 Temporal 编排、Codex 执行、Git worktree 隔离、多 Worker 协作的 Agentic SDLC 平台。它把 AI 写代码从“聊天式生成”升级成“工程化交付流水线”。

## 2. 项目是怎么发展来的

这个项目不是一次性成型的，它大致经历了 5 个阶段。

### 2.1 第一阶段：流程原型

早期目标是先验证 SDLC 流程能否跑通：

```text
用户需求
-> 生成 Spec
-> 生成 Plan
-> 单个 Codex 实现
-> build/test/review/deploy gate
-> 生成报告
```

这个阶段重点是证明：

- FastAPI 可以创建任务。
- Temporal 可以编排长流程。
- artifacts 可以保存 Spec、Plan、Report。
- gate 位置可以接入构建、测试、审查、部署。

早期 gate 中有不少 dry-run 逻辑，因此更像“流程闭环验证”，不是强质量保障。

### 2.2 第二阶段：中文工作台

后来项目增加了中文操作入口：

- Chainlit 中文对话控制台。
- FastAPI 静态控制台 `/console`。
- 最近任务、任务状态、日志、Worker 计划、批准按钮。

这一阶段把项目从“API/Temporal 原型”变成“可以被人操作的软件开发工作台”。

相关代码：

```text
app/chainlit_app.py
app/chainlit_console.py
app/ui/index.html
app/ui/app.js
app/ui/styles.css
```

### 2.3 第三阶段：真实 Codex 接入

项目从 dry-run 模式升级为可以真实调用 Codex CLI：

```text
codex exec ...
codex exec resume <thread_id> ...
```

关键变化：

- `CODEX_DRY_RUN=false` 时真实调用 Codex。
- 每次 Codex 调用记录 prompt、events.jsonl、stderr.log、output.md。
- 保存 `thread_id`，后续可以续跑。
- 支持独立 `CODEX_HOME` 和 Sub2API/CLIProxyAPI 方式接入。

相关代码：

```text
app/runners/codex_exec.py
app/runners/codex_log_parser.py
scripts/start-with-sub2api-codex.sh
scripts/configure-codex-sub2api.sh
```

### 2.4 第四阶段：多 Codex Worker

原来是一个 Codex 尝试完成全部实现。后来升级为：

```text
Manager Agent 先拆任务
-> 多个 Codex Worker 分阶段执行
-> 每个 Worker 有自己的角色、目标、允许路径、依赖关系、thread_id
```

典型 Worker：

```text
data_worker
backend_worker
frontend_worker
infra_docs_worker
integration_review_worker
```

这个阶段解决的问题是：

- 大任务不再压给一个 Codex。
- 不同职责可以拆开执行。
- 同一层无依赖 Worker 可以并行。
- 失败 Worker 可以单独继续。

相关代码：

```text
app/workflows/activities.py
app/workflows/sdlc_workflow.py
app/workflows/worker_plan.py
app/workflows/worker_paths.py
```

### 2.5 第五阶段：闭环 Gate 和批准部署

后续又补强了“不能假完成”的机制：

- Worker 输出 blocked/failed 会被判失败。
- implementation worker 没有改动文件会被判失败。
- build gate 真实执行目标项目构建命令。
- test gate 真实执行测试、typecheck、lint。
- acceptance gate 检查关键交付物是否真的存在。
- deploy gate 默认关闭真实部署，开启后也必须等待用户批准。

核心原则：

```text
Worker 失败
或真实 build/test 失败
或产品验收失败
或部署失败
= run 不能进入 completed
```

相关文档：

```text
docs/closed-loop-gate-hardening.md
docs/approved-remote-deployment.md
docs/multi-codex-worker-resume-setup.md
```

## 3. 当前整体架构

当前平台可以分成 7 层。

### 3.1 用户交互层

作用：让用户通过中文对话或网页控制台操作平台。

主要代码：

```text
app/chainlit_app.py
app/chainlit_console.py
app/ui/index.html
app/ui/app.js
app/ui/styles.css
```

能力：

- 输入中文需求。
- 调用需求顾问。
- 查看最近任务。
- 查看当前任务状态。
- 批准技术方案。
- 批准 Spec。
- 批准部署。
- 查看 Codex 日志。
- 查看 Worker 计划和 Worker 进度。

### 3.2 API 层

作用：提供平台 HTTP API，连接前端、Chainlit、Temporal 和数据库。

主要代码：

```text
app/main.py
app/api/runs.py
app/api/run_service.py
app/api/approvals.py
app/api/approvals_service.py
app/api/artifacts.py
app/api/run_presenter.py
app/api/run_stream.py
```

核心接口：

```text
POST /api/runs
GET  /api/runs
GET  /api/runs/{run_id}
GET  /api/runs/{run_id}/summary
GET  /api/runs/{run_id}/stream
GET  /api/runs/{run_id}/codex-log
POST /api/runs/{run_id}/approve-technical
POST /api/runs/{run_id}/approve-spec
POST /api/runs/{run_id}/approve-deploy
POST /api/runs/{run_id}/workers/{worker_id}/continue
POST /api/runs/{run_id}/resume-workers
```

### 3.3 工作流编排层

作用：控制软件开发生命周期，等待人工审批，按顺序执行 activity。

主要代码：

```text
app/workflows/sdlc_workflow.py
app/workflows/worker.py
app/workflows/activities.py
```

其中：

- `sdlc_workflow.py` 是流程总控。
- `worker.py` 是 Temporal Worker 启动入口。
- `activities.py` 是每一步实际执行逻辑。

### 3.4 AI 执行层

作用：通过 Codex CLI 做需求分析、技术方案、Worker 计划和代码实现。

主要代码：

```text
app/runners/codex_exec.py
app/runners/codex_log_parser.py
```

真实调用方式：

```text
codex exec -C <cwd> --json -m <model> -s <sandbox> --output-last-message <path> <prompt>
```

续跑调用方式：

```text
codex exec resume <thread_id> --json -m <model> ...
```

### 3.5 代码隔离层

作用：通过 Git worktree 隔离每次任务的代码改动。

主要代码：

```text
app/runners/git_worktree.py
```

作用：

- 创建隔离工作区。
- 生成任务分支。
- 检查改动文件。
- 支持 diff、review、PR。
- 避免 Codex 直接污染主目录。

### 3.6 数据记录层

作用：保存任务、步骤、Worker、Codex 调用、Gate 结果和产物元数据。

主要代码：

```text
app/db/models.py
app/db/schema.py
app/db/session.py
```

核心表：

```text
WorkflowRun        一次任务
WorkflowStep       每个流程步骤
CodexCall          每次 Codex 调用
CodexWorkerTask    每个 Worker
GateResult         每个 Gate 结果
Artifact           每个产物文件
```

### 3.7 质量 Gate 层

作用：判断任务是否真的完成。

主要代码：

```text
app/workflows/activities.py
app/gates/build_gate.py
app/gates/test_gate.py
app/gates/review_gate.py
app/gates/deploy_gate.py
```

核心 gate：

```text
build gate       构建检查
test gate        测试、类型检查、lint
review gate      审查证据
acceptance gate  产品级验收
deploy gate      部署检查或真实部署
```

## 4. 从用户输入到任务完成的核心流程

下面是当前平台最重要的主流程。

```text
0. 用户输入中文需求
1. Codex 需求顾问澄清
2. 创建 run
3. Temporal 启动 SDLCWorkflow
4. 生成技术方案
5. 等待用户批准技术方案
6. 生成 Spec
7. 等待用户批准 Spec
8. 生成 Plan
9. Manager Agent 生成 Worker Plan
10. prepare_worktree 准备隔离工作区
11. 多 Codex Worker 分阶段执行
12. 汇总 Worker 结果
13. build/test/review/acceptance gate
14. 生成 deployment-plan
15. 如需部署，等待用户批准部署
16. deploy gate
17. 生成 PR review draft
18. 生成 acceptance report
19. archive_run 归档为 completed
```

如果中途失败：

```text
worker failed
build failed
test failed
review failed
acceptance failed
deploy failed
```

则任务进入：

```text
failed
```

不会进入：

```text
completed
```

## 5. 核心步骤与代码对应关系

### 5.1 FastAPI 启动和路由挂载

文件：

```text
app/main.py
```

核心代码：

```python
app = FastAPI(title=get_settings().app_name, lifespan=lifespan)
app.include_router(runs.router)
app.include_router(approvals.router)
app.include_router(artifacts.router)
```

含义：

- `runs.router` 负责任务创建、查询、继续 Worker。
- `approvals.router` 负责人工批准。
- `artifacts.router` 负责产物查看。

### 5.2 创建 run

文件：

```text
app/api/runs.py
app/api/run_service.py
```

接口：

```text
POST /api/runs
```

核心逻辑：

```python
run_id = str(uuid.uuid4())
temporal_workflow_id = f"sdlc-{run_id}"

run = WorkflowRun(
    id=run_id,
    temporal_workflow_id=temporal_workflow_id,
    requirement=request.requirement,
    status="intake",
)

db.add(run)
db.commit()

await client.start_workflow(
    SDLCWorkflow.run,
    payload,
    id=temporal_workflow_id,
    task_queue=settings.temporal_task_queue,
)
```

含义：

1. 生成平台 run id。
2. 写入 `workflow_runs` 表。
3. 启动 Temporal workflow。
4. 后续生命周期交给 `SDLCWorkflow`。

### 5.3 Temporal 工作流总控

文件：

```text
app/workflows/sdlc_workflow.py
```

核心类：

```python
@workflow.defn
class SDLCWorkflow:
    @workflow.run
    async def run(self, payload: dict[str, Any]) -> dict[str, Any]:
        ...
```

这个类就是整个项目最核心的流程控制器。

它做的事情不是直接写代码，而是按顺序调度 activity：

```python
await workflow.execute_activity("generate_technical_decisions", ...)
await workflow.wait_condition(lambda: self._technical_decision is not None)
await workflow.execute_activity("generate_spec", ...)
await workflow.wait_condition(lambda: self._spec_decision is not None)
await workflow.execute_activity("generate_plan", ...)
await workflow.execute_activity("generate_worker_plan", ...)
await workflow.execute_activity("prepare_worktree", ...)
await workflow.execute_activity("run_codex_worker_task", ...)
await workflow.execute_activity("run_build_gate", ...)
await workflow.execute_activity("run_test_gate", ...)
await workflow.execute_activity("run_acceptance_gate", ...)
await workflow.execute_activity("archive_run", ...)
```

### 5.4 人工批准信号

文件：

```text
app/api/approvals.py
app/api/approvals_service.py
app/workflows/sdlc_workflow.py
```

批准接口示例：

```python
@router.post("/runs/{run_id}/approve-spec")
async def approve_spec(...):
    await signal_run(run, "approve_spec", request.feedback)
```

信号发送：

```python
handle = client.get_workflow_handle(run.temporal_workflow_id)
await handle.signal(SDLCWorkflow.approve_spec, payload)
```

Workflow 接收：

```python
@workflow.signal
async def approve_spec(self, feedback: str | None = None) -> None:
    self._spec_decision = "approved"
    self._spec_feedback = feedback
```

含义：

Temporal workflow 可以停在某个阶段等待人工操作。用户批准后，API 给 workflow 发 signal，workflow 继续往下走。

当前主要人工节点：

```text
技术方案批准
Spec 批准
部署批准
取消任务
继续 Worker
继续 Gate
```

### 5.5 Activity 执行层

文件：

```text
app/workflows/activities.py
```

它是整个项目最大的业务执行文件，包含所有核心 activity。

关键函数：

```text
create_run_record
mark_run_status
generate_technical_decisions
generate_spec
generate_plan
generate_worker_plan
prepare_worktree
run_codex_worker_task
finalize_codex_worker_tasks
run_codex_worker_tasks
run_codex_implementation
generate_deployment_plan
run_build_gate
run_test_gate
run_review_gate
run_acceptance_gate
run_deploy_gate
generate_pr_review_draft
generate_acceptance_report
archive_run
```

可以这样理解：

```text
sdlc_workflow.py 负责“下一步做什么”
activities.py 负责“这一步具体怎么做”
```

### 5.6 生成技术方案

文件：

```text
app/workflows/activities.py
```

函数：

```text
generate_technical_decisions
```

作用：

- 如果 `CODEX_DRY_RUN=true`，用模板生成技术方案。
- 如果 `CODEX_DRY_RUN=false`，调用 Codex 技术顾问。
- 产物写入 `artifacts/<run_id>/technical-decisions.md`。
- 同时保存 Codex prompt、jsonl、stderr、thread_id。

输出：

```text
artifacts/<run_id>/technical-decisions.md
artifacts/<run_id>/technical-advisor/prompt.md
artifacts/<run_id>/technical-advisor/events.jsonl
artifacts/<run_id>/technical-advisor/stderr.log
artifacts/<run_id>/technical-advisor/session.json
```

### 5.7 生成 Spec

文件：

```text
app/workflows/activities.py
```

函数：

```text
generate_spec
```

输出：

```text
artifacts/<run_id>/spec.md
```

作用：

- 把需求固化成规格说明。
- 记录原始需求。
- 记录验收标准。
- 等待用户批准。

### 5.8 生成实现计划

文件：

```text
app/workflows/activities.py
```

函数：

```text
generate_plan
```

输出：

```text
artifacts/<run_id>/plan.md
```

作用：

- 明确实现步骤。
- 说明准备 worktree。
- 说明 Codex 执行。
- 说明 build/test/review/deploy gate。
- 说明验收报告。

### 5.9 Manager Agent 生成 Worker Plan

文件：

```text
app/workflows/activities.py
app/workflows/worker_plan.py
```

函数：

```text
generate_worker_plan
```

作用：

- 根据 requirement、technical decisions、spec、plan 拆任务。
- 生成多个 worker。
- 保存 worker plan。
- 写入数据库 `codex_worker_tasks`。

每个 worker 包含：

```text
sequence
role
stage
objective
allowed_paths
depends_on
thread_id
```

输出：

```text
artifacts/<run_id>/worker-plan/worker-plan.json
artifacts/<run_id>/worker-plan/worker-plan.md
artifacts/<run_id>/worker-plan/manager-output.md
artifacts/<run_id>/worker-plan/manager.jsonl
artifacts/<run_id>/worker-plan/manager.stderr.log
```

### 5.10 准备 Git worktree

文件：

```text
app/workflows/activities.py
app/runners/git_worktree.py
```

函数：

```text
prepare_worktree
```

作用：

- 确定目标项目目录。
- 创建或复用 Git worktree。
- 设置任务分支。
- 支持 `CODEX_SESSION_MODE=resume` 时复用历史 `thread_id` 和工作区。

典型路径：

```text
worktrees/<run_id>-<slug>
```

### 5.11 多 Codex Worker 执行

文件：

```text
app/workflows/sdlc_workflow.py
app/workflows/activities.py
```

Workflow 中分层执行：

```python
worker_layers = _worker_execution_layers(worker_tasks)

for layer in worker_layers:
    layer_results = await asyncio.gather(
        *[
            workflow.execute_activity(
                "run_codex_worker_task",
                {..., "worker": worker_by_role[role]},
            )
            for role in layer
        ]
    )
```

单个 Worker 执行：

```python
def run_codex_worker_task(payload):
    _mark_worker_tasks_running(...)
    result = _execute_single_worker(...)
    _record_worker_execution_result(...)
    return _worker_execution_result_to_payload(result)
```

每个 Worker 产物：

```text
artifacts/<run_id>/codex/workers/<sequence>-<role>/prompt.md
artifacts/<run_id>/codex/workers/<sequence>-<role>/events.jsonl
artifacts/<run_id>/codex/workers/<sequence>-<role>/stderr.log
artifacts/<run_id>/codex/workers/<sequence>-<role>/output.md
artifacts/<run_id>/codex/workers/<sequence>-<role>/session.json
```

### 5.12 Codex CLI 调用

文件：

```text
app/runners/codex_exec.py
```

核心类：

```python
class CodexExecRunner:
    def build_command(self, request: CodexExecRequest) -> list[str]:
        ...

    def run(self, request: CodexExecRequest) -> CodexExecResult:
        ...
```

新会话命令：

```text
codex exec -C <cwd> --json -m <model> -s <sandbox> --output-last-message <output> <prompt>
```

续跑命令：

```text
codex exec resume <thread_id> --json -m <model> -c sandbox_mode="<sandbox>" --output-last-message <output> <prompt>
```

这里要重点说明：

```text
平台本身不是大模型。
平台通过 Codex CLI 调用模型。
平台负责把 prompt、cwd、sandbox、model、thread_id、日志和结果管理起来。
```

### 5.13 Worker 结果判定

文件：

```text
app/workflows/activities.py
```

当前平台不再只看 Codex 进程退出码。

失败条件包括：

```text
exit_code != 0
STATUS: blocked
STATUS: failed
Blocker:
阻塞
未做代码修改
无法完成
not complete
not completed
still absent
implementation worker 没有产生任何改动文件
```

这部分是闭环修复的关键。

核心含义：

```text
Codex 说“我没做完”
或 Codex 实际没有改代码
平台就不能把 Worker 记为成功
```

### 5.14 汇总 Worker 结果

文件：

```text
app/workflows/activities.py
```

函数：

```text
finalize_codex_worker_tasks
```

作用：

- 汇总所有 Worker 的状态。
- 汇总 changed files。
- 写入 aggregate output。
- 如果有失败 Worker，run 进入 failed。
- 如果全部成功，进入 building。

输出：

```text
artifacts/<run_id>/codex/implementation-output.md
```

### 5.15 build gate

文件：

```text
app/workflows/activities.py
```

函数：

```text
run_build_gate
```

作用：

- 自动解析目标项目目录。
- Node 项目执行安装和 build。
- Python 项目执行 pytest。
- 记录日志。
- 任意命令失败则 gate failed。

典型命令：

```text
pnpm install --frozen-lockfile
pnpm run build
npm ci
npm run build
pytest
```

输出：

```text
artifacts/<run_id>/logs/build-gate.log
artifacts/<run_id>/logs/build-command-*.stdout.log
artifacts/<run_id>/logs/build-command-*.stderr.log
```

### 5.16 test gate

文件：

```text
app/workflows/activities.py
```

函数：

```text
run_test_gate
```

作用：

- 根据 `package.json` scripts 运行存在的脚本。
- 常见包括 test、typecheck、lint。
- 只要任一命令失败，gate failed。

典型命令：

```text
pnpm run test
pnpm run typecheck
pnpm run lint
npm run test
npm run typecheck
npm run lint
```

输出：

```text
artifacts/<run_id>/logs/test-gate.log
artifacts/<run_id>/logs/test-command-*.stdout.log
artifacts/<run_id>/logs/test-command-*.stderr.log
```

### 5.17 acceptance gate

文件：

```text
app/workflows/activities.py
```

函数：

```text
run_acceptance_gate
```

作用：

- 不是普通单元测试。
- 它检查用户需求中的关键产品交付物是否真的存在。
- 防止“构建过了，但产品没做完整”。

当前对家教平台等需求会检查：

```text
apps/admin/package.json
apps/admin dependencies include vue
apps/admin dependencies include element-plus
weapp/services/api-client.js
api/openapi.json 关键业务 paths
api upload endpoint
```

输出：

```text
artifacts/<run_id>/logs/acceptance-gate.log
```

### 5.18 deployment plan 和 deploy gate

文件：

```text
app/workflows/activities.py
app/workflows/deployment.py
```

函数：

```text
generate_deployment_plan
run_deploy_gate
```

部署链路：

```text
Codex/平台生成 deployment-plan.md
-> 如果 DEPLOY_ENABLED=false，deploy gate no-op 通过
-> 如果 DEPLOY_ENABLED=true 且 DEPLOY_REQUIRE_APPROVAL=true，等待用户批准
-> 用户批准部署
-> Temporal activity 执行 SSH / rsync / docker compose
-> 记录日志和结果
```

重要边界：

```text
Codex 不直接拿无限制服务器执行权。
真实远程部署必须经过用户批准。
```

输出：

```text
artifacts/<run_id>/deployment-plan.md
artifacts/<run_id>/logs/deploy-gate.log
artifacts/<run_id>/logs/deploy-command-*.stdout.log
artifacts/<run_id>/logs/deploy-command-*.stderr.log
```

### 5.19 生成报告和归档

文件：

```text
app/workflows/activities.py
```

函数：

```text
generate_pr_review_draft
generate_acceptance_report
archive_run
```

作用：

- 生成 PR 审查草稿。
- 生成验收报告。
- 记录最终 artifacts。
- 把 run 状态设置为 `completed`。

注意：

```text
只有 Worker、build、test、review、acceptance、deploy 都通过后，才会走 archive_run。
```

## 6. 数据模型怎么讲

数据库模型在：

```text
app/db/models.py
app/db/schema.py
```

### 6.1 WorkflowRun

代表一次用户任务。

关键字段：

```text
id
temporal_workflow_id
requirement
status
approval_status
repo_url
project_path
worktree_path
branch_name
```

### 6.2 WorkflowStep

代表流程中的一个步骤。

例如：

```text
technical_decisions_generation
spec_generation
plan_generation
worker_plan_generation
worker_implementation
build_gate
test_gate
acceptance_gate
archive_run
```

### 6.3 CodexCall

记录一次 Codex 调用。

关键字段：

```text
mode
prompt_path
cwd
model
sandbox
exit_code
thread_id
output_path
changed_files_json
```

### 6.4 CodexWorkerTask

记录一个 Worker。

关键字段：

```text
sequence
role
stage
status
objective
allowed_paths_json
depends_on_json
worktree_path
thread_id
last_summary
```

### 6.5 GateResult

记录一个 gate 的结果。

关键字段：

```text
gate_name
status
command
exit_code
log_path
passed
```

### 6.6 Artifact

记录一个产物文件。

关键字段：

```text
kind
path
sha256
metadata_json
```

## 7. 状态机怎么讲

状态枚举在：

```text
app/db/schema.py
```

主要 run 状态：

```text
intake
technical_review
technical_approved
technical_rejected
spec_waiting
spec_rejected
approved
planning
worker_planning
worker_executing
implementing
building
testing
reviewing
deploy_waiting
deploy_approved
deploy_rejected
deploying
reporting
completed
failed
cancelled
temporal_start_failed
```

最重要的状态流转：

```text
intake
-> technical_review
-> technical_approved
-> spec_waiting
-> approved
-> planning
-> worker_planning
-> worker_executing / implementing
-> building
-> testing
-> reviewing
-> deploy_waiting / deploying
-> reporting
-> completed
```

失败分支：

```text
任何关键步骤失败 -> failed
用户取消 -> cancelled
Temporal 启动失败 -> temporal_start_failed
部署被拒绝 -> deploy_rejected
```

## 8. artifacts 目录怎么讲

每个 run 都会有一个独立目录：

```text
artifacts/<run_id>/
```

典型结构：

```text
artifacts/<run_id>/
├── technical-decisions.md
├── spec.md
├── plan.md
├── deployment-plan.md
├── acceptance-report.md
├── review.md
├── worker-plan/
│   ├── worker-plan.json
│   ├── worker-plan.md
│   ├── manager-output.md
│   ├── manager.jsonl
│   └── manager.stderr.log
├── codex/
│   ├── implementation-output.md
│   └── workers/
│       └── <sequence>-<role>/
│           ├── prompt.md
│           ├── events.jsonl
│           ├── stderr.log
│           ├── output.md
│           └── session.json
└── logs/
    ├── build-gate.log
    ├── test-gate.log
    ├── acceptance-gate.log
    └── deploy-gate.log
```

这个目录是项目可审计性的关键。

它回答：

```text
需求是什么？
技术方案是什么？
Spec 是什么？
Plan 是什么？
Manager 怎么拆任务？
每个 Worker 收到什么 prompt？
Codex 输出了什么？
改了哪些文件？
构建和测试怎么跑？
为什么失败？
最终验收报告是什么？
```

## 9. 运行配置怎么讲

配置入口：

```text
app/core/config.py
.env
.runtime/runtime.env
```

关键配置：

```text
DATABASE_URL
TEMPORAL_ADDRESS
TEMPORAL_TASK_QUEUE
START_TEMPORAL_WORKFLOWS
CODEX_DRY_RUN
CODEX_MODE
CODEX_PROVIDER
CODEX_MODEL
CODEX_SANDBOX
CODEX_SESSION_MODE
PROJECTS_ROOT
WORKTREES_ROOT
ARTIFACTS_ROOT
DEPLOY_ENABLED
DEPLOY_REQUIRE_APPROVAL
DEPLOY_TARGET_HOST
DEPLOY_TARGET_PORT
DEPLOY_TARGET_USER
DEPLOY_BASE_PATH
```

两种运行模式：

### 9.1 Dry-run 模式

```text
CODEX_DRY_RUN=true
```

作用：

- 不真实调用 Codex。
- 用模板和模拟输出验证流程。
- 适合开发、测试、演示流程。

### 9.2 真实 Codex 模式

```text
CODEX_DRY_RUN=false
CODEX_MODE=exec
CODEX_PROVIDER=sub2api
CODEX_MODEL=gpt-5.4-fast
CODEX_SANDBOX=workspace-write
CODEX_SESSION_MODE=resume
```

作用：

- 真实调用 Codex CLI。
- 真实生成 Worker plan。
- 真实修改代码。
- 真实保存 thread_id。
- 可以续跑。

## 10. 启动方式

标准本地开发：

```bash
uv sync --extra dev
bash scripts/dev-start.sh
bash scripts/run-worker.sh --background
bash scripts/check-stack.sh --require-worker
```

启动 Chainlit：

```bash
bash scripts/run-chainlit.sh --background
bash scripts/check-stack.sh --require-worker --require-chainlit
```

真实 Codex + Chainlit：

```bash
START_CHAINLIT=true bash scripts/start-with-sub2api-codex.sh
```

主要地址：

```text
FastAPI health: http://127.0.0.1:8000/api/health
平台控制台:     http://127.0.0.1:8000/console
Chainlit:       http://127.0.0.1:8501
Temporal UI:    http://127.0.0.1:8233
```

## 11. 这个项目对外讲解的推荐顺序

如果你要向别人讲这个项目，建议按下面顺序讲。

### 11.1 先讲痛点

普通 AI 写代码的问题：

```text
过程不可控
上下文容易断
不知道改了什么
不能多人/多 Agent 分工
失败可能被误判成功
没有审批点
没有构建测试证据
没有验收报告
部署权限不安全
```

### 11.2 再讲定位

```text
这个项目要做的是 AI 软件开发工作台。
它不是让 AI 随便改代码，而是把 AI 写代码放进 SDLC 流程。
```

### 11.3 再讲主流程

```text
中文需求
-> 需求顾问澄清
-> 技术方案
-> 人工批准技术方案
-> Spec
-> 人工批准 Spec
-> Plan
-> Manager 拆 Worker
-> 多 Codex Worker 分工实现
-> Git worktree 隔离改动
-> build/test/review/acceptance gate
-> 部署审批
-> 验收报告
```

### 11.4 再讲技术架构

```text
FastAPI 做平台 API
Chainlit 做中文对话入口
Temporal 做流程编排和等待审批
Codex CLI 做 AI 编码执行
SQLAlchemy 做数据记录
Git worktree 做代码隔离
artifacts 做全流程留痕
Gate 做质量闭环
```

### 11.5 最后讲亮点

```text
1. 中文需求到代码交付闭环
2. 技术方案、Spec、部署都有人工批准
3. Manager Agent 自动拆 Worker
4. 多 Codex Worker 可并行执行
5. 每个 Worker 保存 thread_id，可单独续跑
6. Git worktree 隔离改动
7. build/test/acceptance gate 防止假完成
8. artifacts 全程留痕，可审计、可复盘
9. 部署必须批准，Codex 不直接持有无限制服务器权限
```

## 12. 演示时怎么走

推荐演示路径：

1. 打开 Chainlit：

```text
http://127.0.0.1:8501
```

2. 输入一个需求：

```text
我想做一个家教平台微信小程序，包含学生找老师、老师入驻、订单、评价、管理后台。
```

3. 展示需求顾问如何澄清。

4. 输入：

```text
创建这个任务
```

5. 展示技术方案进入 `technical_review`。

6. 输入：

```text
批准技术
```

7. 展示 Spec 进入 `spec_waiting`。

8. 输入：

```text
批准
```

9. 展示 Worker Plan。

10. 展示每个 Worker：

```text
role
objective
allowed_paths
depends_on
thread_id
status
```

11. 展示 artifacts：

```text
technical-decisions.md
spec.md
plan.md
worker-plan.md
prompt.md
events.jsonl
output.md
build-gate.log
test-gate.log
acceptance-gate.log
acceptance-report.md
```

12. 展示失败不会 completed：

```text
如果 Worker blocked
或 build/test/acceptance failed
平台会进入 failed
```

13. 展示完成条件：

```text
只有全部 gate 通过
才 archive_run
最终 status=completed
```

## 13. 一分钟讲解稿

可以直接这样说：

> 这个项目是一个 Agentic SDLC 平台，用来把 AI 写代码变成工程化流程。用户先用中文描述需求，系统不会马上写代码，而是先让 Codex 做需求顾问和技术顾问。技术方案和 Spec 都要经过人工批准。批准后，Temporal 工作流会生成实现计划，再由 Manager Agent 把任务拆成多个 Codex Worker。每个 Worker 有明确职责、允许路径和依赖关系，在 Git worktree 里隔离执行。执行过程中平台会保存 prompt、Codex 日志、thread_id、改动文件和输出。最后它会跑 build、test、review、acceptance、deploy gate，只有全部通过才会生成验收报告并标记 completed。这样可以避免 AI 代码没做完却被误判成功，也能支持失败续跑和审计复盘。

## 14. 五分钟讲解稿

可以按这个版本展开：

> 这个平台解决的是 AI 写代码不可控的问题。普通方式是人和模型聊天，模型直接改代码，过程中很难知道需求是否明确、技术方案是否合理、改了哪些文件、构建测试有没有真实通过，以及失败后怎么继续。
>
> 所以这个项目把 AI 写代码放进一条 SDLC 流水线里。入口是 Chainlit 中文控制台和 FastAPI API。用户输入需求后，Codex 先作为需求顾问澄清需求，然后平台创建一个 run，并启动 Temporal workflow。
>
> Temporal 是整个流程的大脑。它会先生成技术方案，等待用户批准；再生成 Spec，继续等待用户批准；批准后生成 Plan。然后 Manager Agent 根据需求、Spec 和 Plan 拆出多个 Worker，比如后端 Worker、前端 Worker、数据 Worker、部署文档 Worker、集成审查 Worker。
>
> Worker 执行时不是大家一起乱改，而是每个 Worker 都有 role、objective、allowed_paths 和 depends_on。Temporal 会根据依赖关系分层执行，同一层没有依赖冲突的 Worker 可以并行。每个 Worker 底层调用 Codex CLI，平台保存它的 prompt、events.jsonl、stderr、output 和 thread_id。失败后可以单独继续某个 Worker。
>
> 为了避免污染主项目，平台使用 Git worktree 隔离代码改动。为了避免“假完成”，平台有闭环 gate：build gate 真实构建，test gate 真实跑测试、类型检查和 lint，acceptance gate 检查关键产品交付物是否存在。只要 Worker 阻塞、没有产生代码改动、构建失败、测试失败或验收失败，run 就会进入 failed，不会进入 completed。
>
> 最后，如果部署开启，平台会先生成 deployment plan，等待用户批准，然后由 Temporal activity 执行真实远程部署。Codex 不直接持有无限制服务器执行权。全部通过后，平台生成 PR review draft 和 acceptance report，并归档为 completed。
>
> 所以这个项目的价值不是“调用一次 AI 写代码”，而是把 AI 开发过程变成可审批、可追踪、可续跑、可测试、可验收、可部署的工程系统。

## 15. 最核心代码清单

如果只看核心代码，建议按这个顺序读：

```text
1. app/main.py
   看 FastAPI 如何启动和挂载路由。

2. app/api/runs.py
   看任务创建、任务查询、Worker 继续接口。

3. app/api/run_service.py
   看 run 如何写入数据库，以及如何启动 Temporal workflow。

4. app/workflows/sdlc_workflow.py
   看完整 SDLC 流程如何编排。

5. app/workflows/worker.py
   看 Temporal Worker 注册了哪些 activity。

6. app/workflows/activities.py
   看每个步骤具体如何执行。

7. app/runners/codex_exec.py
   看平台如何调用 Codex CLI。

8. app/runners/git_worktree.py
   看 worktree 如何隔离代码。

9. app/db/models.py
   看数据库保存哪些对象。

10. app/db/schema.py
    看状态机和枚举。

11. app/chainlit_app.py
    看中文对话入口。

12. app/ui/app.js
    看网页控制台如何展示 run、worker、gate、artifact。
```

## 16. 最重要的理解点

理解这个项目时，抓住 4 句话就够了：

```text
1. FastAPI 接收任务，Temporal 编排流程。
2. Codex 负责智能执行，但平台负责约束、记录和验收。
3. 多 Worker 让大任务可拆分、可并行、可续跑。
4. Gate 和 artifacts 让结果可验证、可审计，防止假完成。
```

