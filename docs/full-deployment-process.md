# Agentic SDLC Platform 完整部署流程记录

记录日期：2026-05-09  
项目目录：`/mnt/d/桌面/养虾一梯队/agentic-sdlc-platform`  
Windows 对应目录：`D:\桌面\养虾一梯队\agentic-sdlc-platform`

## 1. 部署结论

本次部署完成的是一个新的、独立于 OpenClaw/OpenMOSS 的 Agentic SDLC 平台原型。

当前已经能跑通：

```text
FastAPI API
Temporal dev server
Temporal worker
SQLite 控制面数据库
Git worktree 隔离
Codex exec 调用层
Spec/Plan/Implementation/Build/Test/Review/Deploy/Report 流程闭环
```

当前默认没有真实调用 Codex 改代码，而是使用：

```dotenv
CODEX_DRY_RUN=true
```

这表示当前验证的是平台流程闭环。后续把 `CODEX_DRY_RUN=false` 后，才会真正调用 `codex exec` 在 worktree 中修改代码。

## 2. 运行位置

文件存放在 Windows D 盘，但命令和服务运行在 WSL Ubuntu 中。

```text
Windows 路径: D:\桌面\养虾一梯队\agentic-sdlc-platform
WSL 路径:     /mnt/d/桌面/养虾一梯队/agentic-sdlc-platform
```

当前服务监听：

```text
API:          http://127.0.0.1:8000/api/health
Temporal UI: http://127.0.0.1:8233
Temporal:    127.0.0.1:7233
Worker queue: sdlc-task-queue
```

## 3. 最终技术选型

最终选型是：

```text
Temporal + LangGraph + Codex CLI/codex exec + FastAPI + DB + Git worktree + CI gates
```

组件分工：

| 组件 | 作用 |
| --- | --- |
| Temporal | 持久化工作流、等待审批、恢复、重试、执行历史 |
| LangGraph | 后续用于 agentic 状态路由和返工决策 |
| FastAPI | 对外 API，提交任务、查状态、审批、查看 artifacts |
| SQLite/Postgres | 控制面状态库，记录 run、step、artifact、gate、Codex call |
| Git worktree | 每次任务隔离代码修改，避免污染主项目 |
| Codex CLI `codex exec` | 非交互式代码执行入口，后续真实写代码 |
| Docker Compose | 目标基础设施方式，保留 Postgres + Temporal + Temporal UI 配置 |

## 4. 开源项目拉取流程

开源项目统一存放在：

```text
/mnt/d/桌面/养虾一梯队/opensource
```

采用两层保存：

```text
opensource/mirrors/*.git      完整 Git mirror
opensource/checkouts/*        本地 checkout
```

已拉取的项目共 17 个：

| 名称 | 地址 | 用途 |
| --- | --- | --- |
| temporal | https://github.com/temporalio/temporal.git | Temporal server |
| temporal-python-sdk | https://github.com/temporalio/sdk-python.git | Python workflow/worker SDK |
| temporal-ui | https://github.com/temporalio/ui.git | Temporal UI |
| langgraph | https://github.com/langchain-ai/langgraph.git | agent 状态图 |
| fastapi | https://github.com/fastapi/fastapi.git | API 框架 |
| postgres | https://github.com/postgres/postgres.git | Postgres 源码参考 |
| sqlalchemy | https://github.com/sqlalchemy/sqlalchemy.git | ORM |
| alembic | https://github.com/sqlalchemy/alembic.git | DB migration |
| docker-compose | https://github.com/docker/compose.git | Compose 参考 |
| pytest | https://github.com/pytest-dev/pytest.git | 测试框架 |
| playwright | https://github.com/microsoft/playwright.git | 浏览器测试 |
| ruff | https://github.com/astral-sh/ruff.git | Python lint |
| mypy | https://github.com/python/mypy.git | 类型检查 |
| httpx | https://github.com/encode/httpx.git | HTTP client |
| pydantic-settings | https://github.com/pydantic/pydantic-settings.git | 配置管理 |
| structlog | https://github.com/hynek/structlog.git | 结构化日志 |
| codex | https://github.com/openai/codex.git | Codex CLI 源码参考 |

状态文件：

```text
opensource/repositories.tsv
opensource/clone-status.tsv
opensource/checkout-status.tsv
opensource/local-repo-summary.tsv
```

注意：

```text
git-lfs 未安装，所以普通 Git 对象、分支、tag 已拉取；LFS payload 未额外 fetch。
```

## 5. 初始环境检查

部署环境是 WSL2 Ubuntu：

```text
Ubuntu 24.04.4 LTS
Kernel: 6.6.87.2-microsoft-standard-WSL2
Python: 3.12.3
uv: 0.11.7
Node: v24.15.0
npm: 11.12.1
Codex CLI: 0.129.0
```

初始发现：

```text
Docker 未安装
Temporal CLI 未安装
本机已有 Postgres 监听 127.0.0.1:5432
本机 8080 被已有 Java 服务占用
Codex MCP Server 命令可启动
```

Codex MCP Server smoke 命令：

```bash
timeout 5s codex mcp-server >/tmp/codex-mcp-server-start.log 2>&1
echo $?
```

结果为 `0`，说明 stdio MCP server 命令本身可启动。

## 6. 系统级安装和配置修改

### 6.1 安装 Docker

执行过：

```bash
sudo apt-get update
sudo DEBIAN_FRONTEND=noninteractive apt-get install -y docker.io docker-compose-v2
```

当前安装版本：

```text
docker.io: 29.1.3-0ubuntu3~24.04.2
docker-compose-v2: 2.40.3+ds1-0ubuntu1~24.04.1
```

验证过：

```bash
docker --version
docker compose version
sudo docker run --rm hello-world
```

`hello-world` 已成功运行。

### 6.2 Docker daemon 代理配置

因为当前 shell 有代理：

```text
HTTP_PROXY=http://127.0.0.1:10808
HTTPS_PROXY=http://127.0.0.1:10808
```

但 Docker daemon 默认没有继承 shell 环境，所以最初拉镜像失败。为 Docker service 添加了 systemd drop-in：

文件：

```text
/etc/systemd/system/docker.service.d/proxy.conf
```

内容：

```ini
[Service]
Environment="HTTP_PROXY=http://127.0.0.1:10808"
Environment="HTTPS_PROXY=http://127.0.0.1:10808"
Environment="NO_PROXY=localhost,127.0.0.1,::1,10.0.0.0/8,172.16.0.0/12,192.168.0.0/16"
```

应用命令：

```bash
sudo systemctl daemon-reload
sudo systemctl restart docker
systemctl show docker --property=Environment
```

### 6.3 Docker 下载并发配置

Docker Hub 大镜像下载多次出现：

```text
TLS handshake timeout
unexpected EOF
short read
```

因此添加 Docker daemon 配置：

文件：

```text
/etc/docker/daemon.json
```

内容：

```json
{
  "max-concurrent-downloads": 1
}
```

应用命令：

```bash
sudo systemctl restart docker
```

### 6.4 MySQL/dpkg 修复

安装 Docker 时发现系统存在无关的 MySQL 包半配置问题：

```text
mysql-server unpacked but not configured
mysql-server-8.0 half configured
```

MySQL 服务启动失败，日志提示：

```text
Can't start server: Bind on TCP/IP port: Address already in use
Do you already have another mysqld server running on port: 3306?
```

为避免 apt/dpkg 后续被卡住，使用临时 `policy-rc.d` 阻止包脚本启动服务，然后完成 dpkg 配置。

执行逻辑：

```bash
BACKUP=/tmp/policy-rc.d.backup.$$
HAD_POLICY=0
if [ -e /usr/sbin/policy-rc.d ]; then
  HAD_POLICY=1
  sudo cp /usr/sbin/policy-rc.d "$BACKUP"
fi

printf '%s\n' '#!/bin/sh' 'exit 101' | sudo tee /usr/sbin/policy-rc.d >/dev/null
sudo chmod +x /usr/sbin/policy-rc.d
sudo systemctl stop mysql || true
sudo DEBIAN_FRONTEND=noninteractive dpkg --configure -a

if [ "$HAD_POLICY" -eq 1 ]; then
  sudo cp "$BACKUP" /usr/sbin/policy-rc.d
else
  sudo rm -f /usr/sbin/policy-rc.d
fi
```

当前状态：

```bash
sudo dpkg --audit
sudo apt-get check
```

均无错误。MySQL 包已配置完成，但 MySQL 服务自身仍因端口绑定问题没有被作为本项目依赖使用。

## 7. 新项目创建流程

创建目录：

```bash
mkdir -p /mnt/d/桌面/养虾一梯队/agentic-sdlc-platform
cd /mnt/d/桌面/养虾一梯队/agentic-sdlc-platform
git init
```

创建目录结构：

```bash
mkdir -p app/{api,core,db/migrations,workflows,graph,runners,gates,prompts,notifications}
mkdir -p tests scripts projects worktrees artifacts docs
touch app/__init__.py app/api/__init__.py app/core/__init__.py app/db/__init__.py
touch app/workflows/__init__.py app/graph/__init__.py app/runners/__init__.py
touch app/gates/__init__.py app/notifications/__init__.py
touch projects/.gitkeep worktrees/.gitkeep artifacts/.gitkeep
```

项目核心文件：

```text
pyproject.toml
.env.example
docker-compose.yml
README.md
.gitignore
uv.lock
```

核心代码目录：

```text
app/main.py
app/api/runs.py
app/api/approvals.py
app/api/artifacts.py
app/core/config.py
app/core/logging.py
app/db/models.py
app/db/session.py
app/workflows/sdlc_workflow.py
app/workflows/activities.py
app/workflows/worker.py
app/graph/state.py
app/graph/nodes.py
app/graph/graph.py
app/runners/codex_exec.py
app/runners/codex_mcp.py
app/runners/git_worktree.py
app/runners/command_runner.py
app/gates/build_gate.py
app/gates/test_gate.py
app/gates/review_gate.py
app/gates/deploy_gate.py
app/notifications/feishu.py
```

脚本：

```text
scripts/dev-start.sh
scripts/run-worker.sh
scripts/dev-stop.sh
scripts/smoke-test.sh
```

测试：

```text
tests/test_api_runs.py
tests/test_codex_exec_runner.py
tests/test_config.py
tests/test_git_worktree.py
tests/test_graph_routing.py
tests/test_sdlc_workflow.py
```

## 8. Python 依赖配置

依赖写在 `pyproject.toml`。

核心依赖：

```toml
dependencies = [
  "fastapi>=0.115.0",
  "uvicorn[standard]>=0.30.0",
  "sqlalchemy>=2.0.0",
  "alembic>=1.13.0",
  "psycopg[binary]>=3.2.0",
  "pydantic-settings>=2.4.0",
  "temporalio>=1.7.0",
  "langgraph>=0.2.0",
  "httpx>=0.27.0",
  "python-dotenv>=1.0.0",
  "structlog>=24.0.0"
]
```

开发依赖：

```toml
dev = [
  "pytest>=8.0.0",
  "pytest-asyncio>=0.23.0",
  "ruff>=0.6.0",
  "mypy>=1.11.0",
  "playwright>=1.46.0"
]
```

pytest 配置：

```toml
[tool.pytest.ini_options]
testpaths = ["tests"]
asyncio_mode = "auto"
pythonpath = ["."]
```

安装命令：

```bash
uv sync --extra dev
```

## 9. 环境变量配置

模板文件：

```text
.env.example
```

内容：

```dotenv
APP_NAME=Agentic SDLC Platform
DATABASE_URL=postgresql+psycopg://agentic_sdlc:agentic_sdlc@127.0.0.1:55432/agentic_sdlc
TEMPORAL_ADDRESS=127.0.0.1:7233
TEMPORAL_TASK_QUEUE=sdlc-task-queue
START_TEMPORAL_WORKFLOWS=true
CODEX_MODE=exec
CODEX_MODEL=gpt-5.4
CODEX_SANDBOX=workspace-write
CODEX_DRY_RUN=true
PROJECTS_ROOT=/mnt/d/桌面/养虾一梯队/agentic-sdlc-platform/projects
WORKTREES_ROOT=/mnt/d/桌面/养虾一梯队/agentic-sdlc-platform/worktrees
ARTIFACTS_ROOT=/mnt/d/桌面/养虾一梯队/agentic-sdlc-platform/artifacts
FEISHU_WEBHOOK_URL=
```

`.env` 是本地文件，已被 `.gitignore` 排除。`scripts/dev-start.sh` 如果发现 `.env` 不存在，会自动执行：

```bash
cp .env.example .env
```

当前默认运行模式会生成：

```text
.runtime/runtime.env
```

当前内容：

```bash
export DATABASE_URL="sqlite+pysqlite:////mnt/d/桌面/养虾一梯队/agentic-sdlc-platform/.runtime/agentic_sdlc.db"
export TEMPORAL_ADDRESS="127.0.0.1:7233"
export TEMPORAL_UI_URL="http://127.0.0.1:8233"
export START_TEMPORAL_WORKFLOWS=true
export CODEX_DRY_RUN="true"
```

## 10. Docker Compose 配置

文件：

```text
docker-compose.yml
```

服务：

```text
postgres:    postgres:16
temporal:    temporalio/auto-setup:1.25
temporal-ui: temporalio/ui:2.31.2
```

端口：

```text
Postgres 容器 5432 -> 主机 55432
Temporal       7233 -> 主机 7233
Temporal UI    8080 -> 主机 8088
```

Postgres 使用 `55432` 是因为本机已有 Postgres 占用 `5432`。

Docker 模式启动命令：

```bash
AGENTIC_STACK_MODE=docker bash scripts/dev-start.sh
```

当前没有把 Docker 模式作为默认模式，原因是 Docker Hub 大镜像拉取在当前网络环境中不稳定。

## 11. 当前默认启动模式

默认模式：

```bash
AGENTIC_STACK_MODE=local
```

不显式设置时，`scripts/dev-start.sh` 会自动使用 local 模式。

local 模式使用：

```text
Temporal CLI dev server
SQLite 控制面数据库
FastAPI
Temporal Worker
```

数据文件：

```text
.runtime/agentic_sdlc.db
.runtime/temporal.db
```

Temporal CLI 下载路径：

```text
.runtime/bin/temporal
.runtime/downloads/temporal_cli_1.7.0_linux_amd64.tar.gz
```

Temporal CLI 版本：

```text
temporal version 1.7.0
Server 1.31.0
UI 2.49.1
```

## 12. 启动流程

### 12.1 启动 API 和 Temporal

命令：

```bash
cd /mnt/d/桌面/养虾一梯队/agentic-sdlc-platform
bash scripts/dev-start.sh
```

脚本行为：

```text
1. 创建 .runtime 和 artifacts
2. 如果没有 .env，则从 .env.example 复制
3. 执行 uv sync --extra dev
4. 根据 AGENTIC_STACK_MODE 判断 local/docker
5. local 模式下载或复用 Temporal CLI
6. 启动 Temporal dev server
7. 写入 .runtime/runtime.env
8. 启动 FastAPI/uvicorn
9. 等待 API ready
```

后台启动使用 `setsid`，避免当前 shell 退出后进程被清理。

Temporal 启动命令：

```bash
setsid .runtime/bin/temporal server start-dev \
  --ip 127.0.0.1 \
  --port 7233 \
  --ui-port 8233 \
  --db-filename "$ROOT_DIR/.runtime/temporal.db" \
  > artifacts/dev-temporal.log 2>&1 < /dev/null &
```

FastAPI 启动命令：

```bash
setsid uv run uvicorn app.main:app --host 127.0.0.1 --port 8000 \
  > artifacts/dev-api.log 2>&1 < /dev/null &
```

### 12.2 启动 worker

命令：

```bash
bash scripts/run-worker.sh --background
```

脚本行为：

```text
1. 读取 .runtime/runtime.env
2. 启动 app.workflows.worker
3. 等待日志出现 Temporal worker started on task queue
4. 写入 .runtime/worker.pid
```

Worker 后台命令：

```bash
setsid uv run python -m app.workflows.worker \
  > artifacts/dev-worker.log 2>&1 < /dev/null &
```

### 12.3 停止服务

命令：

```bash
bash scripts/dev-stop.sh
```

脚本行为：

```text
1. 读取 .runtime/worker.pid，停止 worker
2. 读取 .runtime/api.pid，停止 API
3. 读取 .runtime/temporal.pid，停止 Temporal
4. 如 Docker 可用，执行 sudo docker compose down
```

## 13. FastAPI 接口

健康检查：

```http
GET /api/health
```

创建 run：

```http
POST /api/runs
```

请求示例：

```json
{
  "requirement": "Create a small todo API with tests",
  "project_path": "/mnt/d/桌面/养虾一梯队/agentic-sdlc-platform/projects/todo-api",
  "base_ref": "HEAD"
}
```

查询 run：

```http
GET /api/runs/{run_id}
```

审批 spec：

```http
POST /api/runs/{run_id}/approve-spec
```

拒绝 spec：

```http
POST /api/runs/{run_id}/reject-spec
```

取消 run：

```http
POST /api/runs/{run_id}/cancel
```

查看 artifacts：

```http
GET /api/runs/{run_id}/artifacts
GET /api/artifacts/{artifact_id}
```

## 14. Temporal workflow 流程

当前 workflow 文件：

```text
app/workflows/sdlc_workflow.py
```

流程：

```text
1. create_run_record
2. generate_spec
3. mark_run_status(spec_waiting)
4. wait approve_spec / reject_spec / cancel_run signal
5. generate_plan
6. prepare_worktree
7. run_codex_implementation
8. run_build_gate
9. run_test_gate
10. run_review_gate
11. run_deploy_gate
12. generate_acceptance_report
13. archive_run
```

信号：

```text
approve_spec(feedback: str | None)
reject_spec(feedback: str)
cancel_run(reason: str)
```

Worker 文件：

```text
app/workflows/worker.py
```

同步 activity 通过线程池执行：

```python
ThreadPoolExecutor(max_workers=8)
```

这是因为 Temporal Python SDK 要求同步 activity 配置 `activity_executor`。

## 15. Codex 配置

当前 Codex 模式配置：

```dotenv
CODEX_MODE=exec
CODEX_MODEL=gpt-5.4
CODEX_SANDBOX=workspace-write
CODEX_DRY_RUN=true
```

`codex exec` 调用层：

```text
app/runners/codex_exec.py
```

构造命令：

```bash
codex exec -C <worktree> \
  --json \
  -m <model> \
  -s <sandbox> \
  --output-last-message <output_path> \
  <prompt>
```

当前真实 Codex 修改没有开启，因为：

```dotenv
CODEX_DRY_RUN=true
```

dry-run 会在 worktree 写入：

```text
implementation-notes.md
```

并在 artifacts 下写入：

```text
codex/implementation-output.md
codex/implementation.jsonl
codex/implementation.stderr.log
```

要开启真实 Codex 执行，需要修改 `.env` 或运行环境：

```dotenv
CODEX_DRY_RUN=false
```

然后重新启动服务：

```bash
bash scripts/dev-stop.sh
CODEX_DRY_RUN=false bash scripts/dev-start.sh
bash scripts/run-worker.sh --background
```

注意：开启真实 Codex 后，会产生实际模型调用和文件修改，应继续保持 worktree 隔离。

## 16. Git worktree 配置

worktree 管理文件：

```text
app/runners/git_worktree.py
```

分支命名格式：

```text
agentic/<run_id_short>/<slug>
```

示例：

```text
agentic/b8ff13d3/create-a-small-todo-api-with-tests
```

worktree 目录：

```text
worktrees/<run_id_short>-<slug>
```

示例：

```text
worktrees/b8ff13d3-create-a-small-todo-api-with-tests
```

smoke test 会自动创建 seed repo：

```text
projects/todo-api
```

## 17. Artifacts 和日志

运行产物目录：

```text
artifacts/<run_id>/
```

已验证 run：

```text
b8ff13d3-b132-427c-a88a-5d02d54a1d19
```

产物：

```text
artifacts/b8ff13d3-b132-427c-a88a-5d02d54a1d19/spec.md
artifacts/b8ff13d3-b132-427c-a88a-5d02d54a1d19/plan.md
artifacts/b8ff13d3-b132-427c-a88a-5d02d54a1d19/acceptance-report.md
artifacts/b8ff13d3-b132-427c-a88a-5d02d54a1d19/review.md
artifacts/b8ff13d3-b132-427c-a88a-5d02d54a1d19/logs/build-gate.log
artifacts/b8ff13d3-b132-427c-a88a-5d02d54a1d19/logs/test-gate.log
artifacts/b8ff13d3-b132-427c-a88a-5d02d54a1d19/logs/deploy-gate.log
artifacts/b8ff13d3-b132-427c-a88a-5d02d54a1d19/codex/implementation-output.md
artifacts/b8ff13d3-b132-427c-a88a-5d02d54a1d19/codex/implementation.jsonl
artifacts/b8ff13d3-b132-427c-a88a-5d02d54a1d19/codex/implementation.stderr.log
```

服务日志：

```text
artifacts/dev-api.log
artifacts/dev-temporal.log
artifacts/dev-worker.log
```

这些运行产物被 `.gitignore` 排除，不提交到 Git。

## 18. Smoke test 流程

命令：

```bash
bash scripts/smoke-test.sh
```

脚本流程：

```text
1. 请求 GET /api/health
2. POST /api/runs 创建任务
3. 解析 run_id
4. POST /api/runs/{run_id}/approve-spec 发送审批
5. 轮询 GET /api/runs/{run_id}
6. 等待 status=completed
7. 检查 spec.md、plan.md、acceptance-report.md 是否存在
```

通过输出：

```text
smoke test passed
run_id=b8ff13d3-b132-427c-a88a-5d02d54a1d19
```

## 19. 验证命令和结果

单元测试：

```bash
uv run pytest -q
```

结果：

```text
11 passed
```

Lint：

```bash
uv run ruff check .
```

结果：

```text
All checks passed!
```

服务检查：

```bash
curl -fsS http://127.0.0.1:8000/api/health
curl -fsS http://127.0.0.1:8233
ss -tlnp | rg ':7233|:8233|:8000'
```

已验证监听：

```text
127.0.0.1:8000 FastAPI
127.0.0.1:7233 Temporal gRPC
127.0.0.1:8233 Temporal UI
```

## 20. Git 提交记录

当前项目是独立 Git 仓库。

基础提交：

```text
56d4267 chore: create agentic sdlc platform
7854572 docs: record local startup verification
```

后续文档记录类提交以 `git log --oneline` 的最新输出为准。

## 21. 当前限制

当前还没有完成：

```text
真实 Codex 写代码执行：默认 CODEX_DRY_RUN=true
Codex MCP Server 完整集成：只预留接口
Docker Compose 全量启动：受 Docker Hub 大镜像下载不稳定影响
Postgres 控制面数据库迁移：当前默认使用 SQLite
前端控制台：未做
Feishu 通知：接口预留，未配置 webhook
完整失败返工闭环：基础路由有，生产级返工还需扩展
多 agent 并发：未接入
生产部署：未做
```

## 22. 后续建议顺序

下一步建议按这个顺序推进：

```text
1. 保持 local 模式，把 CODEX_DRY_RUN=false 跑通真实 codex exec
2. 强化 build/test/review gate，失败后把日志反馈给 Codex 返工
3. 加入 Postgres/Alembic migration
4. 网络稳定后恢复 Docker Compose 模式
5. 接入 Codex MCP Server
6. 增加前端控制台
7. 接入 Feishu 通知
8. 做多 agent/worktree 并发执行
```

## 23. 复现部署的最短命令

在当前机器上复现当前 local 模式：

```bash
cd /mnt/d/桌面/养虾一梯队/agentic-sdlc-platform
uv sync --extra dev
bash scripts/dev-start.sh
bash scripts/run-worker.sh --background
bash scripts/smoke-test.sh
```

停止：

```bash
bash scripts/dev-stop.sh
```

查看状态：

```bash
curl http://127.0.0.1:8000/api/health
ss -tlnp | rg ':7233|:8233|:8000'
```
