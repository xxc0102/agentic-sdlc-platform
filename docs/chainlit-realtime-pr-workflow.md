# Chainlit、实时日志和 PR 审查工作流

记录日期：2026-05-12

## 第一阶段：Chainlit 中文对话式控制台

新增入口：

```text
app/chainlit_console.py
app/chainlit_app.py
scripts/run-chainlit.sh
```

启动方式：

```bash
cd /mnt/d/桌面/养虾一梯队/agentic-sdlc-platform
bash scripts/run-chainlit.sh
```

后台启动：

```bash
bash scripts/run-chainlit.sh --background
```

脚本里的关键配置：

```bash
export PLATFORM_API_BASE="${PLATFORM_API_BASE:-http://127.0.0.1:8000}"
export CHAINLIT_PROJECT_PATH="${CHAINLIT_PROJECT_PATH:-/mnt/d/桌面/养虾一梯队/agentic-sdlc-platform}"
export PYTHONPATH="$ROOT_DIR${PYTHONPATH:+:$PYTHONPATH}"
```

Chainlit 启动命令会同时注入 `asyncpg`：

```bash
uv run --with chainlit --with asyncpg chainlit run app/chainlit_app.py
```

原因：Chainlit 2.11.1 的 `/project/settings` 会加载数据层模块。如果临时运行环境只有 `chainlit` 没有 `asyncpg`，首页仍会返回 200，但 `/project/settings` 会报 `ModuleNotFoundError: No module named 'asyncpg'`，浏览器表现就是白屏。

后台启动使用 `setsid`，Chainlit 使用 `--headless`，避免 WSL 里自动打开浏览器失败后进程退出。
脚本会等待 `http://127.0.0.1:8501/project/settings` 真正可访问，失败时输出 `.runtime/chainlit.log`。

真实 Codex 模式下随平台一起启动：

```bash
START_CHAINLIT=true bash scripts/start-with-proxy-codex.sh
```

访问地址：

```text
http://127.0.0.1:8501
```

支持命令：

```text
直接输入你的想法
创建这个任务
直接创建 <需求>
批准技术 <run_id>
批准 <run_id>
状态 <run_id>
日志 <run_id>
最近
帮助
```

当前默认流程不是直接创建任务。直接输入一段需求时，Chainlit 会先调用真实 Codex 需求顾问，生成：

```text
需求草稿
需要你确认的问题
建议技术方向
创建前检查
```

只有当用户回复：

```text
创建这个任务
```

才会把当前需求草稿提交给平台 API，正式进入 Temporal workflow。

如果需要跳过顾问流程，可以使用：

```text
直接创建 <需求>
```

需求顾问的 Codex 对话会保存到：

```text
artifacts/requirement-consultant/<consultation_id>/advice.md
artifacts/requirement-consultant/<consultation_id>/advice.jsonl
artifacts/requirement-consultant/<consultation_id>/advice.stderr.log
```

## 第二阶段：实时 Codex JSONL

`app/runners/command_runner.py` 已从 `subprocess.run(capture_output=True)` 改为 `subprocess.Popen`。

现在 stdout 和 stderr 会在进程执行中持续写入：

```text
artifacts/<run_id>/codex/implementation.jsonl
artifacts/<run_id>/codex/implementation.stderr.log
```

现有接口会读取这些文件：

```text
GET /api/runs/<run_id>/codex-log
GET /api/runs/<run_id>/stream
```

中文工作台已接入 xterm.js：

```text
app/ui/index.html
app/ui/app.js
app/ui/styles.css
```

如果 xterm.js CDN 不可用，页面会自动回退到原来的 `<pre>` 日志视图。

## 自动 AI 结果总结

`GET /api/runs/<run_id>/summary` 新增：

```text
ai_summary.merge_recommendation
ai_summary.changed_files
ai_summary.next_steps
ai_summary.summary_markdown
```

总结内容包括：

- 改了哪些文件
- gate 通过/失败数量
- 是否建议合并
- 下一步应该做什么

当前总结是根据 workflow 结果、gate、changed files、Codex 最终回答生成，不额外消耗 Codex 额度。

## Gitea + PR-Agent

新增：

```text
app/integrations/gitea.py
app/integrations/pr_review.py
```

每次 workflow 在 deploy gate 之后会生成：

```text
artifacts/<run_id>/pr-review.md
```

内容包括：

- Gitea PR title
- Gitea PR body
- base/head branch
- changed files
- gate 结果
- PR-Agent review/improve 命令

可选 Gitea 环境变量：

```bash
export GITEA_BASE_URL="http://127.0.0.1:3000"
export GITEA_TOKEN="<token>"
export GITEA_OWNER="<owner>"
export GITEA_REPO="<repo>"
export GITEA_BASE_BRANCH="main"
```

当前默认不自动 push 分支，也不在未配置 token 时创建远端 PR。这样可以避免误推送或误创建 PR。配置 Gitea 后，下一步可以把 `app/integrations/gitea.py` 接到一个显式的 `create-pr` activity 或 API。

## 本次真实验证

验证 run：

```text
d842262d-ce40-4810-96b5-a0de9d897cf5
```

结果：

```text
status: completed
changed_files: README.md
gate: 4 passed, 0 failed
ai_summary.merge_recommendation: 建议合并
```

生成文件：

```text
artifacts/d842262d-ce40-4810-96b5-a0de9d897cf5/codex/implementation.jsonl
artifacts/d842262d-ce40-4810-96b5-a0de9d897cf5/codex/implementation.stderr.log
artifacts/d842262d-ce40-4810-96b5-a0de9d897cf5/codex/implementation-output.md
artifacts/d842262d-ce40-4810-96b5-a0de9d897cf5/pr-review.md
artifacts/d842262d-ce40-4810-96b5-a0de9d897cf5/acceptance-report.md
```

隔离 worktree：

```text
worktrees/d842262d-readme-md-chainlit
```

实际 diff：

```diff
+## Chainlit 控制台测试
+
+这是一次通过自动化工作流触发的真实验证。
```
