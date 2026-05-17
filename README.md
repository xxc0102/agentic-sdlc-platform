# Agentic SDLC Platform

Workflow-driven software delivery platform built with Temporal, LangGraph, Codex CLI, FastAPI, Chainlit, Postgres, and Git worktrees.

## 标准开发路径

```bash
uv sync --extra dev
bash scripts/dev-start.sh
bash scripts/run-worker.sh --background
bash scripts/check-stack.sh --require-worker
```

- 默认是 `AGENTIC_STACK_MODE=local`，使用本地 SQLite 和 Temporal dev server。
- 如果你要验证 Docker 基础设施，改成 `AGENTIC_STACK_MODE=docker bash scripts/dev-start.sh`。
- 如需中文对话控制台，再补一条 `bash scripts/run-chainlit.sh --background`，然后执行 `bash scripts/check-stack.sh --require-worker --require-chainlit`。

## 演示路径

```bash
START_CHAINLIT=true bash scripts/start-with-proxy-codex.sh
```

这条路径会切到真实 Codex 模式、启动 worker，可选启动 Chainlit，并在结尾自动执行一次健康检查。

## Runtime Modes

The default local mode is safe and deterministic:

```dotenv
CODEX_DRY_RUN=true
```

Set it to `false` after credentials and sandbox rules are ready:

```dotenv
CODEX_DRY_RUN=false
CODEX_MODE=exec
CODEX_MODEL=gpt-5.4
CODEX_SANDBOX=workspace-write
CODEX_SESSION_MODE=resume
```

`CODEX_SESSION_MODE=resume` 会让新任务优先续用同一项目上一轮真实 Codex `thread_id`，并继续在上一轮 worktree 中执行；没有可续用会话时会自动退回新会话。

## 端口与入口

| Component | Local | Docker | Notes |
| --- | --- | --- | --- |
| API health | `http://127.0.0.1:8000/api/health` | `http://127.0.0.1:8000/api/health` | FastAPI 健康检查 |
| Console | `http://127.0.0.1:8000/console` | `http://127.0.0.1:8000/console` | 平台控制台 |
| Temporal gRPC | `127.0.0.1:7233` | `127.0.0.1:7233` | worker / client 连接地址 |
| Temporal UI | `http://127.0.0.1:8233` | `http://127.0.0.1:8088` | local 与 docker 端口不同 |
| Chainlit | `http://127.0.0.1:8501` | `http://127.0.0.1:8501` | 可选启动 |
| Postgres | n/a | `127.0.0.1:55432` | Compose 仅绑定到本机 |

非标准 Postgres 宿主端口 `55432` 用来避开本机已有的 `5432`。Docker Compose 端口现在全部绑定到 `127.0.0.1`，默认不对局域网暴露。

## 日志与排障入口

- `bash scripts/check-stack.sh`：检查 API、Console、Temporal UI；如果检测到 worker / Chainlit pid，也会顺带检查。
- `bash scripts/check-stack.sh --require-worker --require-chainlit`：把 worker 和 Chainlit 也作为必需组件。
- `artifacts/dev-api.log`：FastAPI / console 启动和接口异常。
- `artifacts/dev-worker.log`：Temporal worker 连接、任务消费和续跑日志。
- `artifacts/dev-temporal.log`：local Temporal dev server 日志。
- `.runtime/chainlit.log`：Chainlit UI 启动、认证和页面白屏排查入口。
- `artifacts/<run_id>/...`：单次 run 的 spec、plan、report、Codex stderr 和 gate 日志。

详细说明见 [chainlit.md](/mnt/d/桌面/养虾一梯队/agentic-sdlc-platform/chainlit.md) 和 [docs/operations.md](/mnt/d/桌面/养虾一梯队/agentic-sdlc-platform/docs/operations.md)。
