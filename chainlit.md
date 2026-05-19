# Agentic SDLC 中文控制台

这里是对话式任务入口。可以直接输入需求，也可以点击消息下方按钮操作当前任务。

## 启动

```bash
bash scripts/dev-start.sh
bash scripts/run-worker.sh --background
bash scripts/run-chainlit.sh --background
bash scripts/check-stack.sh --require-worker --require-chainlit
```

- `scripts/run-chainlit.sh` 会优先复用 `.runtime/runtime.env` 里的 `API_BASE_URL`，默认对接 `http://127.0.0.1:8000`。
- 如果你只想看平台控制台，不需要 Chainlit，可以直接打开 `http://127.0.0.1:8000/console`。

## 登录

- 默认账号来自 `CHAINLIT_LOCAL_USERNAME`，默认值是 `admin`。
- 默认密码来自 `CHAINLIT_LOCAL_PASSWORD`，默认值是 `agentic-local`。
- 如需修改，直接改 `.env` 或临时导出环境变量后再执行 `bash scripts/run-chainlit.sh --background`。

## 推荐用法

- 直接输入你的想法：先调用 Codex 需求顾问追问、建议并整理需求，不会立刻创建任务。
- `创建这个任务`：确认当前需求草稿，并创建新的自动化开发任务。
- `创建 <需求>` / `直接创建 <需求>`：跳过需求顾问，直接创建并进入当前任务。

## 历史对话

当前已启用 Chainlit 原生历史对话：

- 首次进入会要求本地登录，默认账号是 `admin`，默认密码是 `agentic-local`。
- 登录后左侧历史记录会保存新的 Chainlit 对话线程。
- 点击左侧历史项会恢复该线程里的用户消息、助手回复和当前任务上下文。
- 文字历史保存在 `.runtime/chainlit_history.db`。
- 上传的原型图、`.fig`、PDF 和其他附件会保存到 `public/chainlit/uploads/`，并通过 Chainlit 的 `elements` 表关联到对应消息。
- 如需改附件保存位置，可以在启动 Chainlit 前设置 `CHAINLIT_UPLOADS_DIR=/absolute/path/to/uploads`。
- 启用前没有持久化的数据无法原样恢复；旧平台任务仍可在 `http://127.0.0.1:8000/console` 查看。

## 可点击按钮

页面底部会显示原生快捷入口，点击后会像你手动输入命令一样执行：

- `最近任务` -> `最近`
- `当前状态` -> `状态`
- `查看日志` -> `日志`
- `问技术顾问` -> `技术顾问 后端用 FastAPI 还是 Spring Boot？`
- `批准技术` -> `批准技术`
- `批准 Spec` -> `批准`

每次帮助、创建、状态、日志、批准等消息下方也会显示快捷按钮：

- `最近任务`：显示最近任务列表，点击某个任务即可切换为当前任务。
- `状态`：查看当前任务状态、gate、改动文件和总结。
- `技术顾问`：围绕当前任务选择常用技术问题，或直接输入 `技术顾问 <你的问题>`。
- `批准技术`：批准当前任务技术方案，继续生成 Spec。
- `批准 Spec`：批准当前任务 Spec，继续执行 Codex。
- `日志`：查看当前任务 Codex JSONL / stderr / 最终回答。

## 文本命令

按钮和文本命令可以混用：

- `最近`
- `状态`
- `日志`
- `批准技术`
- `批准`
- `技术顾问 后端用 FastAPI 还是 Spring Boot？`

上面命令也支持显式 run_id，例如：

- `状态 <run_id>`
- `技术顾问 <run_id> <问题>`

## 健康检查与日志

- `bash scripts/check-stack.sh --require-chainlit`：检查 API、Console、Temporal UI 和 Chainlit `/auth/config`。
- `.runtime/chainlit.log`：Chainlit 起不来、登录异常、页面白屏时先看这里。
- `artifacts/dev-api.log`：Chainlit 能打开但请求平台接口报错时，看 FastAPI 日志。
- `.runtime/chainlit.env`：记录当前 Chainlit URL，供其他脚本复用。
