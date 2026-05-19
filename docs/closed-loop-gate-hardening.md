# 闭环 Gate 修复记录

记录时间：2026-05-17  
项目目录：`/mnt/d/桌面/养虾一梯队/agentic-sdlc-platform`  
目标：让下次执行任务时，平台不能再把“未真实完成的项目”显示为 `completed`。

## 1. 修改背景

在家教平台任务中，Temporal UI 和平台控制台都显示任务已经完成，但实际检查后发现：

- `apps/admin` 管理后台没有生成。
- 小程序仍使用本地 mock repository，没有接真实后端 API。
- 后端 OpenAPI 没覆盖完整前台业务接口。
- 上传链路没有真实闭环。
- build/test/review gate 是 local dry-run，不是真实项目验证。

根因不是 Codex 完全没有工作，而是平台原来的闭环判断太宽松：

- Worker 只要 `codex exec` 进程退出码是 `0`，就被标成成功。
- Worker 明确输出“阻塞”“未做代码修改”，平台也没有判失败。
- build/test gate 写死 dry-run 通过。
- acceptance report 只汇总 gate 布尔值，没有产品级验收。
- workflow 最后会进入 `archive_run`，把 run 状态设置为 `completed`。

因此需要把平台改成“失败优先”：只要 worker 阻塞、真实命令失败、产品验收不通过，就停止工作流并显示失败原因。

## 2. 修改范围

本次主要修改这些文件：

```text
app/workflows/activities.py
app/workflows/sdlc_workflow.py
app/workflows/worker.py
app/workflows/step_catalog.py
tests/test_closed_loop_gates.py
tests/test_worker_plan.py
```

## 3. Worker 结果判定修复

修改文件：

```text
app/workflows/activities.py
```

新增 worker 状态分类逻辑：

```text
_classify_worker_status()
_structured_worker_status()
_BLOCKED_OUTPUT_MARKERS
```

现在 worker 不再只看 `exit_code`。

### 3.1 失败规则

下面情况会被判定为 `failed`：

- `codex exec` 退出码不是 `0`。
- 最终输出包含 `STATUS: blocked`。
- 最终输出包含 `STATUS: failed`。
- 最终输出包含 `Blocker:`。
- 最终输出包含 `阻塞`。
- 最终输出包含 `未做代码修改`。
- 最终输出包含 `无法完成`。
- 最终输出包含 `not complete` / `not completed` / `still absent`。
- implementation worker 没有产生任何改动文件。

### 3.2 新增 worker 输出要求

`build_worker_execution_prompt()` 已要求每个 worker 最终回答开头必须包含一行状态：

```text
STATUS: succeeded
STATUS: blocked
STATUS: failed
```

这样下次 Codex worker 如果遇到路径权限、缺目录、依赖无法安装、需求无法完成等问题，必须明确报告状态，平台会据此中断流程。

### 3.3 解决的问题

这次家教平台里的 `admin_frontend_worker` 曾输出：

```text
未做代码修改。当前被路径约束阻塞
```

旧逻辑会把它标成 `succeeded`。  
新逻辑会把它标成 `failed`，整个 worker pipeline 会失败，后续不会继续显示完成。

## 4. 真实 Build Gate

修改文件：

```text
app/workflows/activities.py
```

原逻辑：

```text
Build gate passed in local dry-run mode.
```

新逻辑会解析目标项目目录并真实执行构建命令。

### 4.1 目标项目解析

新增：

```text
_resolve_gate_project_path()
_candidate_project_from_changed_file()
```

规则：

- 如果改动文件在 `projects/<name>/...` 下，就把 `projects/<name>` 当作目标项目。
- 如果 worktree 根目录有 `package.json` 或 `pyproject.toml`，就用 worktree 根目录。
- 如果 `projects/` 下只有一个项目且有 `package.json`，就用这个项目。

### 4.2 Node 项目命令

新增：

```text
_node_package_manager()
_install_command()
_script_command()
_build_gate_commands()
```

如果目标项目是 pnpm 项目，build gate 会执行：

```bash
pnpm install --frozen-lockfile
pnpm run build
```

如果是 npm 项目，会执行：

```bash
npm ci
npm run build
```

如果是 Python 项目，会执行：

```bash
pytest
```

命令输出会写入：

```text
artifacts/<run_id>/logs/build-gate.log
artifacts/<run_id>/logs/build-command-*.stdout.log
artifacts/<run_id>/logs/build-command-*.stderr.log
```

只要任意命令非 0，build gate 就失败。

## 5. 真实 Test / Typecheck / Lint Gate

修改文件：

```text
app/workflows/activities.py
```

原逻辑：

```text
Test gate passed in local dry-run mode.
```

新逻辑会根据 `package.json` scripts 执行：

```bash
pnpm run test
pnpm run typecheck
pnpm run lint
```

如果项目只配置了其中一部分，就只执行存在的脚本。

命令输出会写入：

```text
artifacts/<run_id>/logs/test-gate.log
artifacts/<run_id>/logs/test-command-*.stdout.log
artifacts/<run_id>/logs/test-command-*.stderr.log
```

只要任意命令非 0，test gate 就失败。

## 6. 新增产品验收 Gate

修改文件：

```text
app/workflows/activities.py
app/workflows/worker.py
app/workflows/step_catalog.py
app/workflows/sdlc_workflow.py
```

新增 Temporal activity：

```text
run_acceptance_gate
```

它不是普通测试，而是检查“用户需求里的关键交付物是否真的存在”。

### 6.1 家教平台验收规则

如果需求里包含微信小程序、管理后台、Vue 3、Element Plus、前后端完整项目等信息，验收 gate 会检查：

```text
apps/admin/package.json
weapp/services/api-client.js
api/openapi.json 里的关键业务路径
```

家教平台当前要求的 OpenAPI 关键路径包括：

```text
/home
/tutors
/tutors/{tutorId}
/needs
/orders
/orders/{orderId}
/orders/{orderId}/reviews
/tutor-applications/me
```

如果需求里包含上传、COS、MinIO、头像、证书等内容，还会检查是否有 `/uploads` 相关接口。

### 6.2 验收日志

验收结果会写入：

```text
artifacts/<run_id>/logs/acceptance-gate.log
```

失败时会记录缺少的项目，例如：

```text
- apps/admin/package.json
- weapp/services/api-client.js
- api/openapi missing paths: /home, /tutors, /orders
```

## 7. Workflow 失败拦截

修改文件：

```text
app/workflows/sdlc_workflow.py
```

新增失败拦截：

```text
build_passed == False      -> raise RuntimeError("Build gate failed")
test_passed == False       -> raise RuntimeError("Test gate failed")
review_passed == False     -> raise RuntimeError("Review gate failed")
acceptance_passed == False -> raise RuntimeError("Product acceptance gate failed")
deploy_passed == False     -> raise RuntimeError("Deployment gate failed")
```

这意味着只要任何 gate 失败，workflow 会进入失败分支：

```text
mark_run_status(status="failed")
```

不会再继续执行：

```text
generate_pr_review_draft
generate_acceptance_report
archive_run
```

因此不会再出现“明明后台没做，却最终 completed”的情况。

## 8. Acceptance Report 增强

修改文件：

```text
app/workflows/activities.py
```

最终报告现在会额外记录：

```text
- Product Acceptance: True/False
```

并增加：

```text
## Acceptance Failures
```

如果有未完成项，会列出来。

## 9. 测试覆盖

新增测试文件：

```text
tests/test_closed_loop_gates.py
```

覆盖内容：

- build gate 会真实执行目标项目命令。
- test gate 在 `typecheck` 失败时会判失败。
- acceptance gate 会拦截家教平台缺少管理后台和 API client。

修改测试文件：

```text
tests/test_worker_plan.py
```

新增覆盖：

- worker 输出“未做代码修改 / 阻塞”时，即使 `codex exec` exit code 是 `0`，也必须使 worker pipeline 失败。

## 10. 验证命令和结果

先跑新增闭环测试：

```bash
uv run pytest tests/test_closed_loop_gates.py tests/test_worker_plan.py::test_run_codex_worker_tasks_fails_when_worker_reports_blocker -q
```

结果：

```text
4 passed in 12.67s
```

再跑 workflow / Temporal / worker 相关测试：

```bash
uv run pytest tests/test_sdlc_workflow.py tests/test_temporal_activity_binding.py tests/test_step_catalog.py tests/test_closed_loop_gates.py tests/test_worker_plan.py -q
```

结果：

```text
23 passed in 14.31s
```

最后跑全量测试：

```bash
uv run pytest -q
```

结果：

```text
143 passed in 30.67s
```

空白检查：

```bash
git diff --check
```

结果：通过，无空白错误。

## 11. 重启记录

修改完成后已重启平台，使新闭环逻辑生效。

停止旧服务：

```bash
./scripts/dev-stop.sh
```

输出：

```text
Local stack stopped
```

使用真实 Codex 模式启动：

```bash
START_CHAINLIT=true ./scripts/start-with-proxy-codex.sh
```

启动结果：

```text
Stack health checks passed
Agentic SDLC Platform started with real Codex mode.
API health:   http://127.0.0.1:8000/api/health
Console:      http://127.0.0.1:8000/console
Chainlit:     http://127.0.0.1:8501
Temporal UI:  http://127.0.0.1:8233
CLIProxyAPI:  http://127.0.0.1:8417/management.html
CODEX_MODEL=gpt-5.4-fast
CODEX_SANDBOX=workspace-write
CODEX_SESSION_MODE=resume
```

## 12. 下次任务的行为变化

下次再执行类似“家教平台完整项目”的任务时：

1. 如果某个 Codex worker 被路径、依赖、目录或权限卡住，它必须输出 `STATUS: blocked` 或 `STATUS: failed`。
2. 平台会把 blocked worker 判为失败。
3. 如果 worker 没有真实改文件，平台不会默认认为它完成了。
4. build gate 会真实执行目标项目构建命令。
5. test gate 会真实执行目标项目测试、类型检查和 lint。
6. acceptance gate 会检查管理后台、小程序 API client、OpenAPI 关键业务接口等交付物。
7. 任意 gate 失败，workflow 会标记为 failed。
8. 只有 worker、build、test、review、acceptance、deploy 都通过，任务才会进入 completed。

## 13. 当前仍需注意

这次修的是平台闭环机制，不是补完家教平台业务项目本身。

也就是说：

- `projects/tutor-platform` 仍然需要继续补管理后台。
- 小程序仍然需要接真实 API。
- 后端仍然需要补完整前台业务接口。
- 上传链路仍然需要补 MinIO/COS 真实上传。

但是下次再让平台执行这些任务时，如果它没有真正完成，平台会失败并给出原因，而不是显示假完成。

