# Agentic SDLC Platform 可转发配置文档

记录日期：2026-05-12

本文档用于把当前这套本地可运行的 Agentic SDLC Platform 配置流程转交给其他人复现。它记录项目目标、17 个参考开源项目的用途、Windows/WSL 路径关系、系统环境、配置文件、启动方式、测试方式、产物路径、真实 Codex 接入方式和当前限制。

注意：本文档不会记录任何 token、账号密钥、CLIProxyAPI 私密配置或 `~/.codex/config.toml` 中的真实凭据。转发给别人时，只能转发结构和地址，不要转发你的密钥文件。

## 1. 项目目标

这不是继续改 OpenClaw / 小龙虾项目，而是重新做一个高标准的自动化软件开发工作流平台。

目标是让一个需求从提交开始，经过规格确认、计划、隔离代码修改、构建、测试、审核、部署检查和验收报告，形成可追踪、可恢复、可审计的完整软件交付流程。

当前选型：

```text
Temporal + LangGraph + Codex CLI/codex exec + FastAPI + DB + Git worktree + quality gates
```

组件分工：

| 组件 | 作用 |
| --- | --- |
| Temporal | 持久化控制工作流，负责流程状态、审批等待、失败重试和执行历史 |
| LangGraph | 规划后续路由，后面用于失败返工、分支判断、多 agent 路由 |
| Codex CLI / codex exec | 真正进入代码目录执行实现任务 |
| FastAPI | 对外提供 API，用于提交需求、审批 spec、查询 run 和读取 artifacts |
| 数据库 | 保存 run、step、Codex 调用、gate 结果、artifact 元数据 |
| Git worktree | 给每个 run 创建隔离工作区，避免直接污染主项目 |
| quality gates | build/test/review/deploy 等质量门禁，记录证据和日志 |

核心原则：

```text
Temporal 控流程
FastAPI 提供入口
Codex 只做代码执行
Git worktree 做隔离
artifacts 记录证据
gates 决定是否通过
```

## 2. 当前目录

当前机器采用 Windows + WSL Ubuntu 方式运行。

主项目：

```text
WSL:     /mnt/d/桌面/养虾一梯队/agentic-sdlc-platform
Windows: D:\桌面\养虾一梯队\agentic-sdlc-platform
```

开源项目归档：

```text
WSL:     /mnt/d/桌面/养虾一梯队/opensource
Windows: D:\桌面\养虾一梯队\opensource
```

CLIProxyAPI：

```text
WSL:     /mnt/d/桌面/CLIProxyAPI-main
Windows: D:\桌面\CLIProxyAPI-main
```

CLIProxyAPI 管理页：

```text
http://127.0.0.1:8417/management.html
```

CLIProxyAPI OpenAI-compatible API 地址：

```text
http://127.0.0.1:8417/v1
```

平台启动后的目标地址：

```text
中文工作台:      http://127.0.0.1:8000/console
Chainlit 控制台: http://127.0.0.1:8501
FastAPI API:     http://127.0.0.1:8000/api/health
FastAPI Docs:    http://127.0.0.1:8000/docs
Temporal UI:     http://127.0.0.1:8233
Temporal gRPC:   127.0.0.1:7233
Worker queue:    sdlc-task-queue
```

## 3. 17 个开源项目是什么

这些仓库拉到本地的目的不是把它们全部嵌入项目源码，而是作为参考源码、实现依据、后续深度集成材料和离线查阅资料。实际运行依赖主要通过 Python 包、Docker 镜像、Temporal CLI 和 Codex CLI 提供。

本地保存结构：

```text
opensource/repositories.tsv
opensource/clone-status.tsv
opensource/checkout-status.tsv
opensource/local-repo-summary.tsv
opensource/mirrors/<name>.git
opensource/checkouts/<name>
opensource/logs/<name>.clone.log
opensource/logs/<name>.checkout.log
```

仓库列表：

| 名称 | 地址 | 当前作用 | 是否核心 |
| --- | --- | --- | --- |
| temporal | https://github.com/temporalio/temporal.git | Temporal 服务端源码参考，理解工作流服务、历史事件、任务队列和本地 server 行为 | 核心 |
| temporal-python-sdk | https://github.com/temporalio/sdk-python.git | Python workflow/activity/worker/client SDK 的源码参考，本项目直接使用 `temporalio` Python 包 | 核心 |
| temporal-ui | https://github.com/temporalio/ui.git | Temporal UI 源码参考，用于查看 workflow 状态和后续 UI 行为参考 | 推荐 |
| langgraph | https://github.com/langchain-ai/langgraph.git | 状态图、agent 路由、失败返工、多步骤决策参考，本项目已预留 graph 层 | 核心 |
| fastapi | https://github.com/fastapi/fastapi.git | HTTP API 框架源码参考，本项目 API 服务直接使用 FastAPI | 核心 |
| postgres | https://github.com/postgres/postgres.git | 生产数据库源码参考；目标生产形态使用 Postgres，当前 local 默认用 SQLite | 核心 |
| sqlalchemy | https://github.com/sqlalchemy/sqlalchemy.git | ORM 源码参考；本项目数据库模型和 session 直接使用 SQLAlchemy | 核心 |
| alembic | https://github.com/sqlalchemy/alembic.git | 数据库 migration 工具源码参考；后续 Postgres 生产化时用于迁移 | 核心 |
| docker-compose | https://github.com/docker/compose.git | 本地多服务编排参考；项目保留 Docker Compose 模式 | 核心 |
| pytest | https://github.com/pytest-dev/pytest.git | Python 单元测试框架，本项目测试用例直接用 pytest | 核心 |
| playwright | https://github.com/microsoft/playwright.git | 浏览器自动化和未来前端验收测试工具 | 核心 |
| ruff | https://github.com/astral-sh/ruff.git | Python lint/format 工具，本项目用 `ruff check .` 做基础质量检查 | 推荐 |
| mypy | https://github.com/python/mypy.git | Python 静态类型检查工具，后续可作为质量门禁之一 | 推荐 |
| httpx | https://github.com/encode/httpx.git | HTTP client，后续用于 webhook、外部 API、回调和测试客户端 | 推荐 |
| pydantic-settings | https://github.com/pydantic/pydantic-settings.git | 环境变量和配置管理，本项目 `Settings` 直接使用它 | 推荐 |
| structlog | https://github.com/hynek/structlog.git | 结构化日志工具，本项目 logging 层已引入 | 推荐 |
| codex | https://github.com/openai/codex.git | Codex CLI 源码参考，用于理解 `codex exec`、sandbox、JSON 日志和 MCP server 行为 | 推荐 |

当前拉取状态：

```text
17 个仓库均已 clone 为 Git mirror
17 个仓库均已 checkout 为可读源码目录
git-lfs 未安装，因此 LFS payload 没有额外 fetch
```

如果别人要求“包含 LFS 文件也完整拉取”，需要先安装：

```bash
sudo apt-get update
sudo apt-get install -y git-lfs
git lfs install
```

然后对需要 LFS 的 checkout 执行：

```bash
git -C opensource/checkouts/<name> lfs pull
```

## 4. 系统环境

当前验证过的环境：

```text
OS: Docker/服务运行在 WSL Ubuntu 24.04.4 LTS
Python: 3.12.3
uv: 0.11.7
Git: 2.43.0
Docker: 29.1.3
Docker Compose: 2.40.3
Codex CLI: 0.129.0
Temporal CLI: 1.7.0
Temporal dev server: Server 1.31.0, UI 2.49.1
```

基础依赖：

```bash
sudo apt-get update
sudo apt-get install -y git curl ca-certificates python3 python3-venv
```

安装 Docker / Docker Compose：

```bash
sudo apt-get update
sudo DEBIAN_FRONTEND=noninteractive apt-get install -y docker.io docker-compose-v2
```

验证 Docker：

```bash
docker --version
docker compose version
sudo docker run --rm hello-world
```

如果用 `uv` 管理 Python 依赖：

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
uv --version
```

如果用真实 Codex 执行：

```bash
codex --version
```

## 5. Docker daemon 配置

Docker 在 WSL 内运行。因为 shell 代理不会自动传给 Docker daemon，所以如果 Docker Hub 镜像拉取不稳定，需要配置 daemon 代理。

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

应用：

```bash
sudo systemctl daemon-reload
sudo systemctl restart docker
systemctl show docker --property=Environment
```

为降低大镜像下载失败概率，配置并发下载数。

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

应用：

```bash
sudo systemctl restart docker
```

说明：当前默认没有使用 Docker Compose 跑全套，因为当时 Docker Hub 大镜像下载不稳定。项目默认用 Temporal CLI + SQLite local 模式。

## 6. MySQL/dpkg 半配置修复

这个问题不是本项目依赖，但当时安装 Docker 时系统存在 MySQL 包半配置状态，会卡住 apt/dpkg。

现象：

```text
mysql-server unpacked but not configured
mysql-server-8.0 half configured
Can't start server: Bind on TCP/IP port: Address already in use
Do you already have another mysqld server running on port: 3306?
```

修复方式是临时阻止包脚本启动服务，然后完成 dpkg 配置：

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

验证：

```bash
sudo dpkg --audit
sudo apt-get check
```

当前项目不依赖 MySQL。这个修复只用于让系统包管理恢复正常。

## 7. 新项目结构

项目根目录：

```bash
cd /mnt/d/桌面/养虾一梯队/agentic-sdlc-platform
```

核心目录：

```text
app/api              FastAPI API
app/core             配置和日志
app/db               SQLAlchemy models/session
app/workflows        Temporal workflow、activities、worker
app/graph            LangGraph 路由骨架
app/runners          codex exec、git worktree、命令执行器
app/gates            build/test/review/deploy gate
app/prompts          后续角色提示词
app/notifications    Feishu 通知预留
app/ui               中文工作台静态页面
scripts              启动、停止、测试脚本
docs                 文档
projects             smoke/临时项目根目录
worktrees            每个 run 的隔离 worktree
artifacts            每个 run 的产物和日志
.runtime             本地运行时数据库、pid、Temporal CLI
```

核心代码：

```text
app/main.py
app/api/runs.py
app/api/approvals.py
app/api/artifacts.py
app/ui/index.html
app/ui/app.js
app/ui/styles.css
app/core/config.py
app/db/models.py
app/workflows/sdlc_workflow.py
app/workflows/activities.py
app/workflows/worker.py
app/runners/codex_exec.py
app/runners/git_worktree.py
```

## 8. Python 依赖配置

文件：

```text
pyproject.toml
```

关键内容：

```toml
[project]
name = "agentic-sdlc-platform"
version = "0.1.0"
requires-python = ">=3.12"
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

[project.optional-dependencies]
dev = [
  "pytest>=8.0.0",
  "pytest-asyncio>=0.23.0",
  "ruff>=0.6.0",
  "mypy>=1.11.0",
  "playwright>=1.46.0"
]

[tool.pytest.ini_options]
testpaths = ["tests"]
asyncio_mode = "auto"
pythonpath = ["."]

[tool.ruff]
line-length = 100
target-version = "py312"
```

安装依赖：

```bash
uv sync --extra dev
```

运行测试：

```bash
uv run pytest -q
uv run ruff check .
```

最近一次已记录验证结果：

```text
pytest: 17 passed
ruff: All checks passed
smoke test: passed, run_id=81fa3811-b7fb-4da7-8d43-0e77f2b9abfd
```

## 9. 应用配置文件

### 9.1 `.env.example`

文件：

```text
/mnt/d/桌面/养虾一梯队/agentic-sdlc-platform/.env.example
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
CODEX_SESSION_MODE=fresh
PROJECTS_ROOT=/mnt/d/桌面/养虾一梯队/agentic-sdlc-platform/projects
WORKTREES_ROOT=/mnt/d/桌面/养虾一梯队/agentic-sdlc-platform/worktrees
ARTIFACTS_ROOT=/mnt/d/桌面/养虾一梯队/agentic-sdlc-platform/artifacts
FEISHU_WEBHOOK_URL=
```

说明：

| 变量 | 作用 |
| --- | --- |
| `APP_NAME` | FastAPI 服务名称 |
| `DATABASE_URL` | 控制面数据库地址；Docker/Postgres 模式使用它 |
| `TEMPORAL_ADDRESS` | Temporal gRPC 地址 |
| `TEMPORAL_TASK_QUEUE` | worker 监听队列 |
| `START_TEMPORAL_WORKFLOWS` | API 创建 run 时是否启动 Temporal workflow |
| `CODEX_MODE` | 当前 Codex runner 模式，现为 `exec` |
| `CODEX_MODEL` | 传给 `codex exec -m` 的模型名 |
| `CODEX_SANDBOX` | 传给 `codex exec -s` 的 sandbox |
| `CODEX_DRY_RUN` | `true` 不真实调用 Codex，`false` 真实调用 Codex |
| `CODEX_SESSION_MODE` | `fresh` 每次新建 Codex 会话；`resume` 优先续用同一项目上一轮真实 Codex `thread_id` |
| `PROJECTS_ROOT` | 默认项目仓库根目录 |
| `WORKTREES_ROOT` | 隔离 worktree 根目录 |
| `ARTIFACTS_ROOT` | 运行产物根目录 |
| `FEISHU_WEBHOOK_URL` | 飞书通知 webhook，当前未配置 |

`.env` 是本地文件，通常从 `.env.example` 复制：

```bash
cp .env.example .env
```

`scripts/dev-start.sh` 如果发现 `.env` 不存在，也会自动复制。

### 9.2 `.runtime/runtime.env`

文件：

```text
/mnt/d/桌面/养虾一梯队/agentic-sdlc-platform/.runtime/runtime.env
```

这个文件由 `scripts/dev-start.sh` 自动生成，当前 local 模式内容：

```bash
export DATABASE_URL="sqlite+pysqlite:////mnt/d/桌面/养虾一梯队/agentic-sdlc-platform/.runtime/agentic_sdlc.db"
export TEMPORAL_ADDRESS="127.0.0.1:7233"
export TEMPORAL_UI_URL="http://127.0.0.1:8233"
export START_TEMPORAL_WORKFLOWS=true
export CODEX_MODE="exec"
export CODEX_MODEL="gpt-5.4"
export CODEX_SANDBOX="workspace-write"
export CODEX_DRY_RUN="false"
export CODEX_SESSION_MODE="resume"
```

说明：

```text
local 模式使用 SQLite: .runtime/agentic_sdlc.db
docker 模式使用 Postgres: 127.0.0.1:55432/agentic_sdlc
CODEX_DRY_RUN=false 表示真实调用 codex exec
CODEX_SESSION_MODE=resume 表示优先用 codex exec resume 续用同一项目上一轮真实会话
```

### 9.3 `app/core/config.py`

关键配置类：

```python
class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "Agentic SDLC Platform"
    database_url: str = "postgresql+psycopg://agentic_sdlc:agentic_sdlc@127.0.0.1:55432/agentic_sdlc"
    temporal_address: str = "127.0.0.1:7233"
    temporal_task_queue: str = "sdlc-task-queue"
    start_temporal_workflows: bool = True

    codex_mode: str = "exec"
    codex_model: str = "gpt-5.4"
    codex_sandbox: str = "workspace-write"
    codex_dry_run: bool = True

    projects_root: Path = Field(default=PROJECT_ROOT / "projects")
    worktrees_root: Path = Field(default=PROJECT_ROOT / "worktrees")
    artifacts_root: Path = Field(default=PROJECT_ROOT / "artifacts")
    feishu_webhook_url: str = ""
```

路径校验要求：

```text
PROJECTS_ROOT / WORKTREES_ROOT / ARTIFACTS_ROOT 必须是绝对路径
```

## 10. Docker Compose 配置

文件：

```text
docker-compose.yml
```

内容：

```yaml
services:
  postgres:
    image: postgres:16
    environment:
      POSTGRES_DB: agentic_sdlc
      POSTGRES_USER: agentic_sdlc
      POSTGRES_PASSWORD: agentic_sdlc
    ports:
      - "55432:5432"
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U agentic_sdlc -d agentic_sdlc"]
      interval: 5s
      timeout: 5s
      retries: 20
    volumes:
      - postgres-data:/var/lib/postgresql/data

  temporal:
    image: temporalio/auto-setup:1.25
    environment:
      DB: postgresql
      DB_PORT: 5432
      POSTGRES_USER: agentic_sdlc
      POSTGRES_PWD: agentic_sdlc
      POSTGRES_SEEDS: postgres
    depends_on:
      postgres:
        condition: service_healthy
    ports:
      - "7233:7233"

  temporal-ui:
    image: temporalio/ui:2.31.2
    environment:
      TEMPORAL_ADDRESS: temporal:7233
      TEMPORAL_CORS_ORIGINS: http://localhost:3000
    depends_on:
      - temporal
    ports:
      - "8088:8080"

volumes:
  postgres-data:
```

端口说明：

| 服务 | 容器端口 | 主机端口 |
| --- | --- | --- |
| Postgres | 5432 | 55432 |
| Temporal | 7233 | 7233 |
| Temporal UI | 8080 | 8088 |

Docker 模式启动：

```bash
AGENTIC_STACK_MODE=docker bash scripts/dev-start.sh
bash scripts/run-worker.sh --background
```

当前默认不是 Docker 模式，因为本机网络拉大镜像曾出现 TLS timeout / unexpected EOF。

## 11. Codex 和 CLIProxyAPI 配置

当前平台通过 `codex exec` 调用 Codex CLI。Codex CLI 自己读取：

```text
~/.codex/config.toml
```

当前 Codex CLI 已配置到 CLIProxyAPI：

```text
http://127.0.0.1:8417/v1
```

不要把真实 `~/.codex/config.toml` 原样发给别人，因为里面可能有 token、账号信息或 provider 私密配置。

可转发的结构示例：

```toml
model = "gpt-5.4"
model_provider = "cliproxyapi"

[model_providers.cliproxyapi]
name = "CLIProxyAPI"
base_url = "http://127.0.0.1:8417/v1"

# 这里按对方自己的 CLIProxyAPI/Codex CLI 配置方式填写。
# 不要在文档里写真实 token。
```

CLIProxyAPI 启动方式：

```text
D:\桌面\CLIProxyAPI-main\start-cli-proxy-api-main.bat
```

WSL 中可以调用：

```bash
cmd.exe /c 'D:\桌面\CLIProxyAPI-main\start-cli-proxy-api-main.bat'
```

验证：

```bash
curl -fsS http://127.0.0.1:8417/management.html >/dev/null && echo ok
codex --version
```

真实 Codex 模式需要：

```bash
CODEX_DRY_RUN=false
CODEX_MODE=exec
CODEX_MODEL=gpt-5.4
CODEX_SANDBOX=workspace-write
```

注意：`CODEX_DRY_RUN=false` 会消耗真实 Codex/CLIProxyAPI 账号额度，并会在隔离 worktree 内真实修改文件。

## 12. 启动脚本

### 12.1 默认 local 启动

命令：

```bash
cd /mnt/d/桌面/养虾一梯队/agentic-sdlc-platform
bash scripts/dev-start.sh
bash scripts/run-worker.sh --background
```

`scripts/dev-start.sh` 做的事情：

```text
1. 进入项目根目录
2. 创建 .runtime 和 artifacts
3. 如果没有 .env，复制 .env.example
4. 执行 uv sync --extra dev
5. 读取 AGENTIC_STACK_MODE，默认 local
6. local 模式下载或复用 Temporal CLI
7. 启动 Temporal dev server: 127.0.0.1:7233，UI: 8233
8. 写入 .runtime/runtime.env
9. 启动 FastAPI: 127.0.0.1:8000
10. 等待 /api/health 可访问
```

local 模式数据文件：

```text
.runtime/agentic_sdlc.db
.runtime/temporal.db
```

服务日志：

```text
artifacts/dev-temporal.log
artifacts/dev-api.log
artifacts/dev-worker.log
```

pid 文件：

```text
.runtime/temporal.pid
.runtime/api.pid
.runtime/worker.pid
```

### 12.2 使用 CLIProxyAPI 启动真实 Codex 模式

命令：

```bash
cd /mnt/d/桌面/养虾一梯队/agentic-sdlc-platform
bash scripts/start-with-proxy-codex.sh
```

脚本行为：

```text
1. 检查 http://127.0.0.1:8417/management.html
2. 如果不可访问，尝试调用 D:\桌面\CLIProxyAPI-main\start-cli-proxy-api-main.bat
3. 设置 CODEX_DRY_RUN=false
4. 设置 CODEX_MODE=exec
5. 设置 CODEX_MODEL=gpt-5.4
6. 设置 CODEX_SANDBOX=workspace-write
7. 启动 dev-start.sh
8. 后台启动 Temporal worker
```

脚本启动成功后目标输出：

```text
Agentic SDLC Platform started with real Codex mode.
Console:      http://127.0.0.1:8000/console
API:          http://127.0.0.1:8000/api/health
Temporal UI:  http://127.0.0.1:8233
CLIProxyAPI:  http://127.0.0.1:8417/management.html
CODEX_MODEL=gpt-5.4
CODEX_SANDBOX=workspace-write
```

### 12.3 dry-run 模式

用于不消耗 Codex 额度的流程验证：

```bash
cd /mnt/d/桌面/养虾一梯队/agentic-sdlc-platform
bash scripts/dev-stop.sh
CODEX_DRY_RUN=true bash scripts/dev-start.sh
bash scripts/run-worker.sh --background
```

dry-run 模式不会真实调用 Codex，只会在 worktree 写入：

```text
implementation-notes.md
```

并生成模拟 Codex artifacts：

```text
artifacts/<run_id>/codex/implementation-output.md
artifacts/<run_id>/codex/implementation.jsonl
artifacts/<run_id>/codex/implementation.stderr.log
```

### 12.4 停止

命令：

```bash
bash scripts/dev-stop.sh
```

脚本行为：

```text
1. 停止 worker pid
2. 停止 api pid
3. 停止 temporal pid
4. 如果 Docker 可用，尝试 docker compose down
```

## 13. 中文工作台和 API 使用方式

推荐日常操作入口：

```text
http://127.0.0.1:8000/console
```

中文工作台已经可以完成：

```text
创建任务
查看最近任务
查看步骤进度
查看 spec / plan / report
批准 spec
查看 Codex JSONL / stderr / 最终回答
查看 gate 结果
查看 changed files
查看 artifacts 和 worktree 路径
```

API 调试界面：

```text
http://127.0.0.1:8000/docs
```

健康检查：

```bash
curl -fsS http://127.0.0.1:8000/api/health
```

最近任务列表：

```bash
curl -s http://127.0.0.1:8000/api/runs | uv run python -m json.tool
```

提交任务：

```bash
curl -s -X POST http://127.0.0.1:8000/api/runs \
  -H "Content-Type: application/json" \
  -d '{
    "requirement": "给 README.md 增加一个项目介绍章节",
    "project_path": "/mnt/d/桌面/养虾一梯队/agentic-sdlc-platform",
    "base_ref": "HEAD"
  }'
```

返回示例：

```json
{
  "run_id": "<uuid>",
  "temporal_workflow_id": "sdlc-<uuid>",
  "status": "intake"
}
```

审批 spec：

```bash
curl -s -X POST "http://127.0.0.1:8000/api/runs/<run_id>/approve-spec" \
  -H "Content-Type: application/json" \
  -d '{"feedback":"Approved. Continue implementation."}'
```

拒绝 spec 并要求重写：

```bash
curl -s -X POST "http://127.0.0.1:8000/api/runs/<run_id>/reject-spec" \
  -H "Content-Type: application/json" \
  -d '{"feedback":"请补充验收标准和风险约束。"}'
```

取消 run：

```bash
curl -s -X POST "http://127.0.0.1:8000/api/runs/<run_id>/cancel" \
  -H "Content-Type: application/json" \
  -d '{"reason":"用户取消"}'
```

查询 run：

```bash
curl -s "http://127.0.0.1:8000/api/runs/<run_id>" | uv run python -m json.tool
```

查看工作台汇总：

```bash
curl -s "http://127.0.0.1:8000/api/runs/<run_id>/summary" | uv run python -m json.tool
```

查看 Codex 日志：

```bash
curl -s "http://127.0.0.1:8000/api/runs/<run_id>/codex-log" | uv run python -m json.tool
```

查看任务 SSE 状态流：

```bash
curl -s "http://127.0.0.1:8000/api/runs/<run_id>/stream"
```

列出 artifacts：

```bash
curl -s "http://127.0.0.1:8000/api/runs/<run_id>/artifacts" | uv run python -m json.tool
```

新增接口说明：

| 接口 | 作用 |
| --- | --- |
| `GET /api/runs` | 最近任务列表 |
| `GET /api/runs/{run_id}/summary` | 中文工作台详情页使用的汇总数据 |
| `GET /api/runs/{run_id}/codex-log` | 读取 `implementation.jsonl`、stderr、最终回答 |
| `GET /api/runs/{run_id}/stream` | SSE 推送任务状态和日志快照 |

中文工作台实现文件：

```text
app/ui/index.html
app/ui/app.js
app/ui/styles.css
```

中文工作台后端汇总逻辑主要在：

```text
app/api/runs.py
```

## 14. Temporal 工作流

文件：

```text
app/workflows/sdlc_workflow.py
```

当前流程：

```text
1. create_run_record
2. generate_spec
3. mark_run_status(spec_waiting)
4. 等待 approve_spec / reject_spec / cancel_run signal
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

Temporal signals：

```text
approve_spec(feedback: str | None)
reject_spec(feedback: str)
cancel_run(reason: str)
```

Worker：

```text
app/workflows/worker.py
```

Task queue：

```text
sdlc-task-queue
```

查看 Temporal UI：

```text
http://127.0.0.1:8233
```

## 15. Codex exec 执行方式

文件：

```text
app/runners/codex_exec.py
```

构造出来的命令格式：

```bash
codex exec -C <worktree> \
  --json \
  -m <CODEX_MODEL> \
  -s <CODEX_SANDBOX> \
  --output-last-message <artifact_output_path> \
  <prompt>
```

如果本次任务选择续用真实会话，并且同一 `project_path` 下存在上一轮成功 Codex 调用，平台会改用：

```bash
codex exec resume <thread_id> \
  --json \
  -m <CODEX_MODEL> \
  -c 'sandbox_mode="<CODEX_SANDBOX>"' \
  --output-last-message <artifact_output_path> \
  <prompt>
```

重要限制：`codex exec resume` 当前不支持 `-C/--cd`，所以平台在 resume 模式下会复用上一轮 Codex 会话对应的 worktree，保证“对话上下文”和“代码现场”一致。如果找不到可续用的 `thread_id`，会自动退回 fresh 模式并创建新的 worktree。

当前 prompt 生成位置：

```text
app/workflows/activities.py
build_implementation_prompt(requirement)
```

当前不是固定一句 prompt，而是按需求类型生成执行边界：

| 任务类型 | Codex 执行要求 |
| --- | --- |
| 通用任务 | 只在隔离 worktree 内执行，尊重需求文件范围，报告 changed files 和验证证据 |
| README / Markdown / 文档类任务 | 只修改指定文档文件，不修改代码、测试、lockfile 或配置 |
| README / 文档类任务验证 | 不跑全量测试，只做 `git diff --check`、`git status --short` 和最终 diff 检查 |
| 代码类任务 | 运行相关 targeted local tests，可能卡住的命令要使用短超时 |

这样做的原因：真实测试发现旧 prompt 过于泛化，README-only 任务也可能让 Codex 自行尝试全量测试，导致执行时间变长。现在文档类任务会被明确限制在轻量验证路径。

输出文件：

```text
artifacts/<run_id>/codex/implementation-output.md
artifacts/<run_id>/codex/implementation.jsonl
artifacts/<run_id>/codex/implementation.stderr.log
artifacts/<run_id>/codex/implementation-prompt.md
artifacts/<run_id>/codex/session.json
```

当前 `CommandRunner` 使用 `subprocess.Popen`，会在 `codex exec` 执行中持续写入 JSONL 和 stderr 文件。工作台通过 SSE 读取这些文件，并用 xterm.js 展示执行过程。

`session.json` 会记录：

```json
{
  "mode": "fresh 或 resume",
  "thread_id": "Codex 真实 thread/session id",
  "resumed_from_thread_id": "续用来源 thread id",
  "resumed_from_run_id": "续用来源 run id",
  "cwd": "本次 Codex 实际工作目录",
  "model": "实际模型",
  "sandbox": "sandbox 配置"
}
```

真实测试记录：

```text
Run ID: 0227295b-db2d-4a91-b991-28ecf6f589bb
Status: completed
Codex mode: real codex exec through CLIProxyAPI
Worktree: worktrees/0227295b-modify-readme-md-by-adding-a-section-tit
Changed file: README.md
```

真实测试新增内容：

```md
## Real Codex Test

This file was changed by a real codex exec run through CLIProxyAPI.
```

对应 artifacts：

```text
artifacts/0227295b-db2d-4a91-b991-28ecf6f589bb/spec.md
artifacts/0227295b-db2d-4a91-b991-28ecf6f589bb/plan.md
artifacts/0227295b-db2d-4a91-b991-28ecf6f589bb/acceptance-report.md
artifacts/0227295b-db2d-4a91-b991-28ecf6f589bb/codex/implementation-output.md
artifacts/0227295b-db2d-4a91-b991-28ecf6f589bb/codex/implementation.jsonl
artifacts/0227295b-db2d-4a91-b991-28ecf6f589bb/codex/implementation.stderr.log
```

执行边界修正后的真实测试记录：

```text
Run ID: 4495975e-5c90-4900-ad43-e5eebe2ebd48
Status: completed
Requirement: 给 README.md 增加 Prompt Boundary Smoke Test 章节，只修改 README.md
Worktree: worktrees/4495975e-readme-md-prompt-boundary-smoke-test-rea
Changed file: README.md
Verification: git diff --check + git status --short
Full test suite: not run, because this was README-only
```

## 16. Git worktree 隔离

文件：

```text
app/runners/git_worktree.py
```

分支命名：

```text
agentic/<run_id_short>/<slug>
```

worktree 目录：

```text
worktrees/<run_id_short>-<slug>
```

查看修改：

```bash
git -C worktrees/<worktree-name> status --short
git -C worktrees/<worktree-name> diff
```

把结果合回主项目时，不要直接自动覆盖。建议人工 review 后再合并：

```bash
cd /path/to/original/project
git diff <worktree-path>
```

或从 worktree 中提交后再走正常分支合并流程。

## 17. Artifacts 和日志

每个 run 的产物目录：

```text
artifacts/<run_id>/
```

常见文件：

```text
spec.md
plan.md
acceptance-report.md
review.md
logs/build-gate.log
logs/test-gate.log
logs/deploy-gate.log
codex/implementation-output.md
codex/implementation.jsonl
codex/implementation.stderr.log
```

服务日志：

```text
artifacts/dev-api.log
artifacts/dev-temporal.log
artifacts/dev-worker.log
```

worktree 创建日志：

```text
worktrees/<worktree-name>.worktree.stdout.log
worktrees/<worktree-name>.worktree.stderr.log
```

本地数据库：

```text
.runtime/agentic_sdlc.db
.runtime/temporal.db
```

最近真实 run 状态快照：

```text
.runtime/0227295b-db2d-4a91-b991-28ecf6f589bb-status.json
.runtime/last-real-codex-run-id
```

## 18. Smoke test

脚本：

```text
scripts/smoke-test.sh
```

执行：

```bash
bash scripts/smoke-test.sh
```

流程：

```text
1. GET /api/health
2. POST /api/runs 创建任务
3. 解析 run_id
4. POST /api/runs/{run_id}/approve-spec
5. 轮询 GET /api/runs/{run_id}
6. 等待 status=completed
7. 检查 spec.md、plan.md、acceptance-report.md
```

注意：如果当前 `CODEX_DRY_RUN=false`，smoke test 也可能触发真实 Codex 执行并消耗额度。只想验证流程时，先切到 dry-run：

```bash
bash scripts/dev-stop.sh
CODEX_DRY_RUN=true bash scripts/dev-start.sh
bash scripts/run-worker.sh --background
bash scripts/smoke-test.sh
```

## 19. 从零复现顺序

给别人配置时，建议按这个顺序：

1. 准备 WSL Ubuntu 24.04 或类似 Linux 环境。
2. 安装 `git`、`curl`、Python 3.12、`uv`。
3. 安装 Docker / Docker Compose，必要时配置 daemon 代理。
4. 安装 Codex CLI，并确认 `codex --version` 可用。
5. 准备 CLIProxyAPI，确认 `http://127.0.0.1:8417/management.html` 可访问。
6. 配置 `~/.codex/config.toml` 指向自己的 CLIProxyAPI `http://127.0.0.1:8417/v1`。
7. 拉取或复制 `agentic-sdlc-platform` 项目。
8. 进入项目执行 `uv sync --extra dev`。
9. 先用 dry-run 启动并跑 smoke test。
10. dry-run 通过后，再用 `scripts/start-with-proxy-codex.sh` 启动真实 Codex 模式。
11. 提交一个小需求，审批 spec，检查 worktree diff 和 artifacts。

最短 dry-run 命令：

```bash
cd /mnt/d/桌面/养虾一梯队/agentic-sdlc-platform
uv sync --extra dev
bash scripts/dev-stop.sh
CODEX_DRY_RUN=true bash scripts/dev-start.sh
bash scripts/run-worker.sh --background
bash scripts/smoke-test.sh
```

最短真实 Codex 命令：

```bash
cd /mnt/d/桌面/养虾一梯队/agentic-sdlc-platform
bash scripts/start-with-proxy-codex.sh
```

## 20. 当前已经做到什么

当前已经完成：

```text
平台项目已创建
FastAPI API 已实现
中文工作台第一版已实现
Temporal workflow 已实现
Temporal worker 已实现
SQLite local 控制面数据库已可用
Git worktree 隔离已可用
Codex exec runner 已可用
CLIProxyAPI 代理 Codex 已接入
真实 codex exec 已跑通过
artifacts 能记录 spec/plan/report/Codex 输出/gate 日志
单元测试和 ruff 已跑通过
```

中文工作台第一版包含：

```text
新建任务表单
最近任务列表
任务步骤进度
Spec 展示和审批按钮
Plan / 验收报告展示
Codex JSONL / stderr / 最终回答展示
Gate 结果展示
changed files 展示
artifacts/worktree 路径展示
SSE 状态刷新
```

已验证的真实 Codex 流程：

```text
API 创建 run
Temporal 调度 workflow
worker 执行 activity
prepare_worktree 创建隔离目录
codex exec 通过 CLIProxyAPI 调用真实 Codex
Codex 在 worktree 修改 README.md
artifacts 保存执行输出
workflow completed
```

## 21. 当前限制

还没有完成：

```text
真实 build gate：当前 build gate 仍是 dry-run log
真实 test gate：当前 test gate 仍是 dry-run log
真实 review gate：当前 review gate 是 stub
失败后自动返工：workflow 还没有把 gate 失败日志反馈给 Codex 重试
前端控制台：已有第一版中文工作台，但还不是 React/Vite 工程，也没有 diff viewer
Codex 实时过程：底层已改为 Popen 逐行写 artifacts，前端通过 SSE + xterm.js 展示
多 agent 并发：还没有实现并行 worker/worktree 任务拆分
Codex MCP Server：只保留 scaffold，当前主路径是 codex exec
Postgres 生产化：Docker Compose 已有，但默认 local SQLite
Alembic migration：依赖已加入，迁移目录/生产迁移还未完善
Feishu 通知：接口预留，webhook 未配置
生产部署：还未做 systemd/service、权限隔离、队列隔离和认证
```

已新增但默认不自动外发的 PR 审查能力：

```text
artifacts/<run_id>/pr-review.md
app/integrations/gitea.py
app/integrations/pr_review.py
```

Gitea 环境变量：

```bash
export GITEA_BASE_URL="http://127.0.0.1:3000"
export GITEA_TOKEN="<token>"
export GITEA_OWNER="<owner>"
export GITEA_REPO="<repo>"
export GITEA_BASE_BRANCH="main"
```

未配置 Gitea token 时，只生成 PR 草案，不自动 push 或创建远端 PR。

## 22. 后续推进顺序

建议顺序：

1. 实现真实 build/test gate，根据项目类型自动运行 `npm test`、`pytest`、`mvn test` 等。
2. gate 失败后，把日志作为上下文送回 Codex 返工。
3. 强化 spec/plan prompt，让 Codex 每次实现前拿到更清晰的验收标准。
4. 把 `CommandRunner` 改成 `subprocess.Popen`，实时读取 `codex exec --json` stdout。
5. 给中文工作台增加 diff viewer，直接展示 worktree diff。
6. 做 Postgres + Alembic migration，替换 local SQLite 为生产控制面数据库。
7. 接入 Feishu 通知。
8. 做多 worktree / 多 agent 并发。
9. 评估 Codex MCP Server 是否替代或补充 `codex exec`。
10. 做认证、权限、密钥隔离和生产部署脚本。

## 23. 常见排错

检查端口：

```bash
ss -tlnp | rg ':7233|:8233|:8000|:8417'
```

检查 API：

```bash
curl -fsS http://127.0.0.1:8000/api/health
```

检查 Temporal UI：

```bash
curl -fsS http://127.0.0.1:8233 >/dev/null && echo ok
```

检查 CLIProxyAPI：

```bash
curl -fsS http://127.0.0.1:8417/management.html >/dev/null && echo ok
```

查看服务日志：

```bash
tail -n 100 artifacts/dev-api.log
tail -n 100 artifacts/dev-temporal.log
tail -n 100 artifacts/dev-worker.log
```

重新启动：

```bash
bash scripts/dev-stop.sh
bash scripts/dev-start.sh
bash scripts/run-worker.sh --background
```

真实 Codex 模式重新启动：

```bash
bash scripts/dev-stop.sh
bash scripts/start-with-proxy-codex.sh
```

检查当前 runtime 配置：

```bash
cat .runtime/runtime.env
```

检查最近 worktree 修改：

```bash
find worktrees -maxdepth 1 -type d | sort
git -C worktrees/<worktree-name> status --short
git -C worktrees/<worktree-name> diff
```

检查 artifacts：

```bash
find artifacts/<run_id> -maxdepth 4 -type f | sort
```

检查项目测试：

```bash
uv run pytest -q
uv run ruff check .
```
