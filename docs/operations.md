# Operations

## 标准开发

```bash
bash scripts/dev-start.sh
bash scripts/run-worker.sh --background
bash scripts/check-stack.sh --require-worker
```

- `AGENTIC_STACK_MODE=local` 是默认值，使用本地 SQLite 和 Temporal dev server。
- 如果要验证 Docker 基础设施，执行 `AGENTIC_STACK_MODE=docker bash scripts/dev-start.sh`，然后再跑 `bash scripts/check-stack.sh --require-worker`。

## 演示路径

```bash
START_CHAINLIT=true bash scripts/start-with-proxy-codex.sh
```

这条路径会启动真实 Codex 模式、worker，并在 `START_CHAINLIT=true` 时拉起 Chainlit。

## 端口矩阵

| Component | Local | Docker |
| --- | --- | --- |
| API health | `http://127.0.0.1:8000/api/health` | `http://127.0.0.1:8000/api/health` |
| Console | `http://127.0.0.1:8000/console` | `http://127.0.0.1:8000/console` |
| Temporal gRPC | `127.0.0.1:7233` | `127.0.0.1:7233` |
| Temporal UI | `http://127.0.0.1:8233` | `http://127.0.0.1:8088` |
| Chainlit | `http://127.0.0.1:8501` | `http://127.0.0.1:8501` |
| Postgres | n/a | `127.0.0.1:55432` |

Docker Compose 对外端口统一绑定到 `127.0.0.1`，不默认暴露到其他网卡。

## 健康检查

```bash
bash scripts/check-stack.sh
bash scripts/check-stack.sh --require-worker
bash scripts/check-stack.sh --require-worker --require-chainlit
```

- `scripts/dev-start.sh` 会把 `API_BASE_URL`、`API_HEALTH_URL`、`CONSOLE_URL`、`TEMPORAL_UI_URL` 写入 `.runtime/runtime.env`。
- `scripts/run-chainlit.sh` 会把 `CHAINLIT_URL` 和 `CHAINLIT_AUTH_CONFIG_URL` 写入 `.runtime/chainlit.env`。

## API 操作

提交 run：

```bash
curl -s -X POST http://127.0.0.1:8000/api/runs \
  -H "Content-Type: application/json" \
  -d '{"requirement":"Create a small todo API with tests","project_path":"/absolute/path/to/project","base_ref":"HEAD"}'
```

批准 Spec：

```bash
curl -s -X POST http://127.0.0.1:8000/api/runs/<run_id>/approve-spec \
  -H "Content-Type: application/json" \
  -d '{"feedback":"Spec approved. Continue implementation."}'
```

`artifacts/<run_id>/` 下会保存 spec、plan、acceptance report、Codex stderr 和 gate 日志。

## 日志与排障

- `artifacts/dev-api.log`：API、console 和 `/api/health` 相关问题。
- `artifacts/dev-worker.log`：worker 没连上 Temporal、任务不继续跑、resume 异常。
- `artifacts/dev-temporal.log`：local Temporal dev server 启动失败或端口冲突。
- `.runtime/chainlit.log`：Chainlit 登录、页面白屏、前端初始化失败。
- `docker compose ps` 和 `docker compose logs`：只在 `AGENTIC_STACK_MODE=docker` 下使用。

## 停止

```bash
bash scripts/dev-stop.sh
```
