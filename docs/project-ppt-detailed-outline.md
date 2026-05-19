# Agentic SDLC Platform PPT 详细讲解大纲

整理时间：2026-05-18  
适用场景：课程答辩、项目汇报、产品路演、技术分享  
推荐时长：15-25 分钟  
推荐页数：18-22 页  
项目目录：`/mnt/d/桌面/养虾一梯队/agentic-sdlc-platform`

## 0. PPT 讲解主线

这份 PPT 不建议按“代码文件一个一个讲”的方式展开。更好的主线是：

```text
为什么需要这个平台
-> 这个平台解决什么问题
-> 整体架构是什么
-> 核心流程怎么跑
-> 多 Codex Worker 怎么工作
-> 如何防止 AI 假完成
-> 代码结构和关键实现在哪里
-> 演示路径和项目亮点
```

核心表达：

> 这个项目不是简单调用 AI 写代码，而是把 AI 写代码放进一条可审批、可追踪、可续跑、可测试、可验收、可部署的软件工程流水线。

## 1. 推荐 PPT 总目录

建议完整版本做 21 页：

```text
01. 项目封面
02. 项目背景：AI 写代码的问题
03. 项目目标：从聊天生成到工程交付
04. 项目定位：Agentic SDLC Platform
05. 项目发展过程
06. 整体架构图
07. 技术栈与模块分工
08. 从需求到完成的完整流程
09. 用户入口：Chainlit 与 Console
10. API 层：FastAPI 如何创建和查询任务
11. 工作流层：Temporal 如何编排 SDLC
12. 人工审批机制：技术方案、Spec、部署
13. Manager Agent：如何拆分 Worker
14. 多 Codex Worker：分阶段执行与续跑
15. Codex CLI 执行机制
16. Git Worktree：代码隔离和改动追踪
17. Gate 闭环：Build/Test/Review/Acceptance/Deploy
18. 数据库与 artifacts 留痕
19. 部署安全设计
20. 演示流程
21. 项目亮点、价值和未来规划
```

如果汇报时间只有 10 分钟，可以压缩成 10 页：

```text
01. 封面
02. 背景痛点
03. 项目定位
04. 整体架构
05. 核心流程
06. 多 Codex Worker
07. Gate 闭环
08. 数据与产物留痕
09. 演示路径
10. 项目总结
```

下面按完整 21 页详细展开。

---

## 第 1 页：项目封面

### 页面标题

```text
Agentic SDLC Platform
基于 Codex 的智能软件开发生命周期平台
```

### 页面内容

建议放 3 行副标题：

```text
从中文需求到代码实现、测试验收和部署
多 Agent 分工协作的软件开发工作台
FastAPI + Temporal + Codex CLI + Chainlit + Git Worktree
```

底部可以放：

```text
项目路径：D:\桌面\养虾一梯队\agentic-sdlc-platform
汇报人：xxx
日期：2026-05-18
```

### 讲解话术

> 我这个项目叫 Agentic SDLC Platform。它不是一个普通网页系统，而是一个智能软件开发工作台。它的目标是把用户的一句中文需求，经过需求确认、技术方案审批、Spec 审批、多 Codex Worker 执行、构建测试、验收和部署，变成一条可追踪的软件交付流程。

### 配图建议

封面可以放一条流程线：

```text
中文需求 -> AI 分析 -> 多 Worker 实现 -> Gate 验收 -> 交付报告
```

---

## 第 2 页：项目背景：AI 写代码的问题

### 页面标题

```text
背景：AI 写代码为什么还需要工程化平台？
```

### 页面内容

列出痛点：

```text
1. 需求不清晰，AI 容易直接开始写代码
2. 技术方案没有审批，架构选择不可控
3. 单个 AI 会话上下文容易过长，任务容易失控
4. 不知道 AI 改了哪些文件，过程不可追踪
5. 构建、测试、验收经常没有真实执行
6. 失败后难以定位原因，也难以续跑
7. 部署权限如果直接交给 AI，安全边界不清楚
```

### 讲解话术

> 现在直接让 AI 写代码，最大的问题不是它不会写，而是过程不可控。用户可能只说了一句话，AI 就开始实现；实现完以后，也不一定真的跑过构建和测试。更严重的是，有时 AI 明确说自己被阻塞或者没做完，但系统仍然可能把任务显示成 completed。所以我这个项目的出发点，是把 AI 写代码放进一个规范的软件开发生命周期里。

### 配图建议

左侧放“普通 AI 写代码”：

```text
用户一句话 -> AI 改代码 -> 不知道是否真的完成
```

右侧放“工程化 AI 开发”：

```text
需求 -> 审批 -> 实现 -> 测试 -> 验收 -> 报告
```

---

## 第 3 页：项目目标：从聊天生成到工程交付

### 页面标题

```text
项目目标：让 AI 写代码变成可控的软件交付流程
```

### 页面内容

可以用 6 个关键词：

```text
可确认：先澄清需求，再进入开发
可审批：技术方案、Spec、部署都有人类批准
可拆分：Manager Agent 拆成多个 Worker
可追踪：prompt、日志、产物、改动文件全部保存
可续跑：Worker 保存 thread_id，可继续执行
可验收：build/test/acceptance gate 防止假完成
```

### 讲解话术

> 所以项目目标不是单纯做一个 AI 代码生成器，而是做一个 AI 软件交付平台。它要回答几个问题：需求有没有确认？技术方案有没有审批？代码是谁改的？哪个 Worker 改的？失败在哪里？能不能继续？最后是不是真的通过了构建、测试和产品验收？

### 配图建议

做成 6 个卡片，每个卡片一个关键词：

```text
确认 / 审批 / 拆分 / 追踪 / 续跑 / 验收
```

---

## 第 4 页：项目定位：Agentic SDLC Platform

### 页面标题

```text
项目定位：AI 软件开发生命周期平台
```

### 页面内容

一句话定义：

```text
Agentic SDLC Platform 是一个用 Temporal 编排、Codex 执行、Git Worktree 隔离、多 Worker 协作的智能软件开发工作台。
```

核心能力：

```text
1. 中文需求输入和需求顾问
2. 技术方案与 Spec 审批
3. Manager Agent 自动拆分任务
4. 多 Codex Worker 分阶段执行
5. 构建、测试、验收和部署 Gate
6. artifacts 全流程留痕
7. 失败后继续 Worker 或 Gate
```

### 讲解话术

> 它的定位可以理解为一个 Agentic SDLC 平台。SDLC 是软件开发生命周期，Agentic 是指多个智能 Agent 参与其中。这里 Codex 不只是一个聊天助手，而是作为需求顾问、技术顾问、Manager Agent 和 Worker 参与整个开发流程。

### 配图建议

中心放 `Agentic SDLC Platform`，周围放：

```text
需求顾问
技术顾问
Manager Agent
Codex Workers
Gate
Artifacts
```

---

## 第 5 页：项目发展过程

### 页面标题

```text
项目演进：从流程原型到闭环交付平台
```

### 页面内容

按时间/阶段展示：

```text
阶段 1：流程原型
单个 Codex + Spec/Plan + dry-run gate

阶段 2：中文工作台
Chainlit 对话入口 + Console 控制台

阶段 3：真实 Codex 接入
codex exec + events.jsonl + thread_id

阶段 4：多 Worker 协作
Manager Agent 拆任务 + 多 Codex Worker 分阶段执行

阶段 5：闭环 Gate
真实 build/test/acceptance gate，失败不能 completed

阶段 6：批准式部署
部署前生成 plan，用户批准后由 Temporal 执行
```

### 讲解话术

> 这个项目不是一次性完成的。最开始是验证流程能不能跑通，后来加了中文工作台，再接入真实 Codex。接着从单个 Codex 实现升级成 Manager 拆任务、多 Worker 执行。最后又补了闭环 Gate，解决“未完成但显示 completed”的问题，并增加了批准式远程部署。

### 配图建议

横向时间线：

```text
流程原型 -> 中文工作台 -> 真实 Codex -> 多 Worker -> 闭环 Gate -> 批准部署
```

### 引用文档

```text
docs/current-project-flow.md
docs/multi-codex-worker-resume-setup.md
docs/closed-loop-gate-hardening.md
docs/approved-remote-deployment.md
```

---

## 第 6 页：整体架构图

### 页面标题

```text
整体架构：交互层、API 层、工作流层、执行层、记录层
```

### 页面内容

建议画成分层架构：

```text
┌──────────────────────────────────────┐
│ 用户交互层                             │
│ Chainlit 中文控制台 / Web Console       │
└──────────────────────────────────────┘
                  │
                  v
┌──────────────────────────────────────┐
│ API 层                                │
│ FastAPI: runs / approvals / artifacts │
└──────────────────────────────────────┘
                  │
                  v
┌──────────────────────────────────────┐
│ 工作流编排层                           │
│ Temporal SDLCWorkflow                 │
└──────────────────────────────────────┘
       │             │              │
       v             v              v
┌──────────┐   ┌──────────────┐   ┌────────────┐
│ Codex CLI│   │ Git Worktree │   │ Gate 系统   │
└──────────┘   └──────────────┘   └────────────┘
       │             │              │
       v             v              v
┌──────────────────────────────────────┐
│ 数据与产物层                           │
│ SQLAlchemy DB / artifacts / logs       │
└──────────────────────────────────────┘
```

### 讲解话术

> 整体架构可以分成五层。最上面是用户交互层，用户通过 Chainlit 或 Console 操作。然后是 FastAPI API 层，负责创建任务、查询状态、发送审批。真正控制流程的是 Temporal。Temporal 会调用 Codex CLI、Git worktree 和各种 Gate。最后所有状态、日志和产物都会写入数据库和 artifacts。

### 代码引用

```text
app/main.py
app/api/runs.py
app/workflows/sdlc_workflow.py
app/workflows/activities.py
app/runners/codex_exec.py
app/db/models.py
```

---

## 第 7 页：技术栈与模块分工

### 页面标题

```text
技术栈：每个组件只做一件关键事情
```

### 页面内容

建议做表格：

| 模块 | 技术/代码 | 作用 |
| --- | --- | --- |
| 中文交互 | Chainlit | 中文需求、命令、审批、日志查看 |
| Web 控制台 | HTML/CSS/JS | 浏览器查看 run、worker、gate |
| API 服务 | FastAPI | 任务创建、查询、审批、artifact 接口 |
| 工作流 | Temporal | 长流程编排、等待审批、失败恢复 |
| AI 执行 | Codex CLI | 需求顾问、技术顾问、Manager、Worker |
| 数据库 | SQLAlchemy + SQLite/Postgres | 保存 run、step、worker、gate |
| 代码隔离 | Git Worktree | 隔离任务改动，支持 diff/review |
| 质量门禁 | Gate Activities | build/test/review/acceptance/deploy |
| 产物留痕 | artifacts | 保存 spec、plan、prompt、日志、报告 |

### 讲解话术

> 这里每个组件的职责是比较清楚的。FastAPI 不是直接跑所有流程，而是启动和查询任务；Temporal 不是写代码，而是编排流程；Codex 不是直接拥有全部权限，而是在平台约束下执行；Git worktree 负责代码隔离；Gate 负责判断是否真的完成。

---

## 第 8 页：从需求到完成的完整流程

### 页面标题

```text
核心流程：从中文需求到 completed
```

### 页面内容

放完整流程：

```text
用户输入中文需求
-> Codex 需求顾问澄清
-> 创建 run
-> 生成技术方案
-> 用户批准技术方案
-> 生成 Spec
-> 用户批准 Spec
-> 生成 Plan
-> Manager Agent 拆 Worker
-> 准备 Git worktree
-> 多 Codex Worker 执行
-> 汇总 Worker 结果
-> Build/Test/Review/Acceptance Gate
-> 生成部署方案
-> 用户批准部署
-> Deploy Gate
-> PR Review Draft
-> Acceptance Report
-> completed
```

### 讲解话术

> 这条流程的核心特点是：它不是用户说完需求就马上写代码，而是先走需求澄清、技术方案、Spec 和审批。只有审批后才进入实现。实现也不是一个 Codex 从头写到尾，而是由 Manager 拆成多个 Worker。最后必须经过 Gate，只有全部通过才 completed。

### 配图建议

建议用横向流程图，分成 5 个阶段：

```text
需求阶段 | 审批阶段 | 实现阶段 | 验收阶段 | 交付阶段
```

---

## 第 9 页：用户入口：Chainlit 与 Console

### 页面标题

```text
用户入口：中文对话工作台 + 平台控制台
```

### 页面内容

两个入口：

```text
Chainlit 中文控制台
http://127.0.0.1:8501

FastAPI Web Console
http://127.0.0.1:8000/console
```

Chainlit 支持：

```text
输入需求
创建任务
查看最近任务
查看状态
查看日志
批准技术
批准 Spec
批准部署
技术顾问提问
继续 Worker
```

Console 支持：

```text
任务列表
流程进度
Worker 计划
Gate 结果
artifacts 文档
Codex 日志
```

### 讲解话术

> 用户不需要直接操作 Temporal 或命令行。主要入口有两个：Chainlit 是中文对话入口，更适合自然语言操作；Console 是浏览器控制台，更适合看任务状态、Worker 计划、日志和产物。

### 代码引用

```text
app/chainlit_app.py
app/chainlit_console.py
app/ui/app.js
app/ui/index.html
```

---

## 第 10 页：API 层：FastAPI 如何创建和查询任务

### 页面标题

```text
FastAPI：平台的任务接口层
```

### 页面内容

主要接口：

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
```

创建任务核心逻辑：

```text
生成 run_id
-> 写入 WorkflowRun
-> 生成 temporal_workflow_id
-> start_workflow(SDLCWorkflow.run)
```

### 讲解话术

> FastAPI 是平台的接口层。创建任务时，它先生成 run_id，把需求和状态写入数据库，然后启动一个 Temporal workflow。后续查询状态、查看日志、发送审批，都是通过 API 完成的。

### 代码引用

```text
app/main.py
app/api/runs.py
app/api/run_service.py
app/api/approvals.py
```

---

## 第 11 页：工作流层：Temporal 如何编排 SDLC

### 页面标题

```text
Temporal：整个软件开发流程的大脑
```

### 页面内容

放伪代码：

```python
create_run_record()

generate_technical_decisions()
wait approve_technical

generate_spec()
wait approve_spec

generate_plan()
generate_worker_plan()
prepare_worktree()

run_codex_worker_task()
finalize_codex_worker_tasks()

run_build_gate()
run_test_gate()
run_review_gate()
run_acceptance_gate()

generate_deployment_plan()
wait approve_deploy
run_deploy_gate()

generate_pr_review_draft()
generate_acceptance_report()
archive_run()
```

### 讲解话术

> Temporal 的价值在于它可以管理长流程。软件开发不是一个短请求，里面有等待用户审批、调用 Codex、执行构建测试、失败后恢复等步骤。Temporal workflow 就像流程大脑，它决定下一步做什么；具体每一步则由 activity 执行。

### 代码引用

```text
app/workflows/sdlc_workflow.py
app/workflows/worker.py
app/workflows/activities.py
```

---

## 第 12 页：人工审批机制

### 页面标题

```text
人工审批：关键决策不交给 AI 自动越权
```

### 页面内容

三个主要审批点：

```text
1. 技术方案审批
   状态：technical_review
   操作：批准技术 / reject_technical

2. Spec 审批
   状态：spec_waiting
   操作：批准 / reject_spec

3. 部署审批
   状态：deploy_waiting
   操作：批准部署 / reject_deploy
```

审批实现：

```text
API 接收批准
-> signal_run()
-> Temporal workflow signal
-> workflow 继续执行
```

### 讲解话术

> 这个平台强调 AI 不应该越过关键决策点。技术方案、Spec 和部署都需要人类批准。实现上，FastAPI 接收到批准请求后，会向 Temporal workflow 发送 signal，workflow 收到 signal 后才继续往下走。

### 代码引用

```text
app/api/approvals.py
app/api/approvals_service.py
app/workflows/sdlc_workflow.py
```

---

## 第 13 页：Manager Agent 如何拆分 Worker

### 页面标题

```text
Manager Agent：把大任务拆成多个可执行 Worker
```

### 页面内容

输入：

```text
用户需求
技术方案
Spec
Plan
项目路径
```

输出：

```text
worker-plan.json
worker-plan.md
```

每个 Worker 包含：

```text
sequence      执行序号
role          Worker 角色
stage         所属阶段
objective     目标
allowed_paths 允许修改路径
depends_on    依赖的 Worker
thread_id     Codex 会话 ID
```

### 讲解话术

> Manager Agent 的作用是把一个大需求拆成多个小任务。比如一个家教平台，可以拆成数据模型 Worker、后端 API Worker、小程序 Worker、管理后台 Worker、集成审查 Worker。每个 Worker 都有明确目标和允许修改的路径，这样可以减少互相覆盖和任务失控。

### 代码引用

```text
app/workflows/activities.py
app/workflows/worker_plan.py
app/db/models.py
```

---

## 第 14 页：多 Codex Worker 分阶段执行与续跑

### 页面标题

```text
多 Codex Worker：分工、并行、可续跑
```

### 页面内容

执行方式：

```text
1. 根据 depends_on 计算执行层级
2. 同一层 Worker 可以并行执行
3. 后一层等待前一层完成
4. 某个 Worker 失败后，任务进入 failed
5. 修复或继续 Worker 后，可以 resume-workers
```

示例：

```text
第 1 层：data_worker
第 2 层：backend_worker + frontend_worker
第 3 层：integration_review_worker
```

每个 Worker 保存：

```text
prompt.md
events.jsonl
stderr.log
output.md
session.json
thread_id
changed_files
```

### 讲解话术

> 多 Worker 的关键是分阶段执行。没有依赖关系的 Worker 可以并行，有依赖关系的 Worker 必须等前置任务完成。每个 Worker 调用一次 Codex，并保存自己的 thread_id。这样失败后不是整个任务重来，而是可以针对某个 Worker 继续执行。

### 代码引用

```text
app/workflows/sdlc_workflow.py
app/workflows/activities.py
app/api/runs.py
```

---

## 第 15 页：Codex CLI 执行机制

### 页面标题

```text
Codex CLI：AI 执行层，但由平台管理
```

### 页面内容

新会话：

```text
codex exec -C <cwd> --json -m <model> -s <sandbox> --output-last-message <output> <prompt>
```

续跑：

```text
codex exec resume <thread_id> --json -m <model> ...
```

平台负责：

```text
准备 prompt
设置 cwd
设置 sandbox
选择 model
保存 JSONL 事件
保存 stderr
保存最终输出
解析 thread_id
记录 changed_files
判断 worker 状态
```

### 讲解话术

> 平台本身不是大模型，它通过 Codex CLI 调用模型。Codex 负责智能分析和代码修改，平台负责把它放进受控环境里执行，并保存所有输入输出。这样后续可以追踪它为什么这样改、改了哪些文件、失败在哪里。

### 代码引用

```text
app/runners/codex_exec.py
app/runners/codex_log_parser.py
app/runners/command_runner.py
```

---

## 第 16 页：Git Worktree 代码隔离

### 页面标题

```text
Git Worktree：让 AI 改代码可控、可追踪
```

### 页面内容

作用：

```text
1. 每个 run 使用独立工作区
2. 避免污染主项目目录
3. 支持任务分支
4. 方便统计 changed_files
5. 支持后续 diff、review、PR
```

典型路径：

```text
worktrees/<run_id>-<slug>
```

为什么需要：

```text
AI 自动写代码时，必须知道：
- 它在哪个目录改
- 改了哪些文件
- 能不能合并
- 能不能回滚
- 能不能继续
```

### 讲解话术

> Git worktree 是这个平台里很重要的一层。因为 AI 自动写代码必须有隔离环境，不能直接污染主项目。worktree 让每个任务有自己的工作目录和分支，也方便后面统计改动文件、做 review 和生成 PR。

### 代码引用

```text
app/runners/git_worktree.py
app/workflows/activities.py
```

---

## 第 17 页：Gate 闭环机制

### 页面标题

```text
Gate 闭环：防止 AI “假完成”
```

### 页面内容

Gate 列表：

```text
Build Gate
真实执行项目构建命令

Test Gate
真实执行 test/typecheck/lint

Review Gate
生成审查证据

Acceptance Gate
检查关键产品交付物是否存在

Deploy Gate
部署关闭时 no-op，部署开启时执行真实部署命令
```

失败规则：

```text
Worker blocked -> failed
Worker failed -> failed
Worker 没有改动 -> failed
Build 失败 -> failed
Test 失败 -> failed
Acceptance 失败 -> failed
Deploy 失败 -> failed
```

### 讲解话术

> 这是项目后期最重要的增强。早期系统容易出现“AI 没做完但状态 completed”的问题。现在平台改成失败优先：只要 Worker 阻塞、真实构建失败、测试失败、产品验收失败或部署失败，就不能进入 completed。

### 代码引用

```text
app/workflows/activities.py
docs/closed-loop-gate-hardening.md
```

---

## 第 18 页：数据库与 artifacts 留痕

### 页面标题

```text
全过程留痕：数据库记录状态，artifacts 保存证据
```

### 页面内容

数据库核心表：

```text
WorkflowRun        一次任务
WorkflowStep       每个流程步骤
CodexCall          每次 Codex 调用
CodexWorkerTask    每个 Worker
GateResult         每个 Gate 结果
Artifact           每个产物文件
```

Artifacts 示例：

```text
technical-decisions.md
spec.md
plan.md
worker-plan.md
prompt.md
events.jsonl
stderr.log
output.md
build-gate.log
test-gate.log
acceptance-gate.log
acceptance-report.md
```

### 讲解话术

> 这个平台不是只看最终结果，而是把过程全部留下来。数据库记录 run、step、worker、gate 的状态；artifacts 保存技术方案、Spec、Plan、Codex prompt、事件日志、错误日志和验收报告。这样失败后可以复盘，成功后也可以审计。

### 代码引用

```text
app/db/models.py
app/db/schema.py
app/api/artifacts.py
```

---

## 第 19 页：部署安全设计

### 页面标题

```text
部署安全：真实部署必须经过用户批准
```

### 页面内容

部署流程：

```text
生成 deployment-plan.md
-> 判断 DEPLOY_ENABLED
-> 如果需要审批，状态进入 deploy_waiting
-> 用户点击批准部署
-> Temporal activity 执行 SSH / rsync / docker compose
-> 记录 deploy gate 日志
```

安全边界：

```text
Codex 不直接持有无限制服务器执行权
部署默认关闭
部署必须显式批准
敏感凭据不写入 artifacts
部署日志单独记录
```

### 讲解话术

> 部署部分也做了安全边界。Codex 可以生成或补充部署方案，但真实 SSH、rsync、docker compose 命令不是由 Codex 随便执行，而是由 Temporal activity 在用户批准后执行。这样既保留自动化能力，又避免 AI 直接拥有无限制服务器权限。

### 代码/文档引用

```text
app/workflows/deployment.py
app/workflows/activities.py
docs/approved-remote-deployment.md
```

---

## 第 20 页：演示流程

### 页面标题

```text
演示路径：从一个中文需求开始
```

### 页面内容

演示步骤：

```text
1. 打开 Chainlit 控制台
   http://127.0.0.1:8501

2. 输入需求
   我想做一个家教平台微信小程序，包含学生找老师、老师入驻、订单、评价和管理后台。

3. 展示需求顾问结果

4. 创建任务
   创建这个任务

5. 展示技术方案并批准
   批准技术

6. 展示 Spec 并批准
   批准

7. 展示 Worker Plan

8. 展示 Codex Worker 日志和 thread_id

9. 展示 build/test/acceptance gate

10. 展示 acceptance-report.md
```

### 讲解话术

> 演示时我会从一个中文需求开始，展示平台不会直接写代码，而是先生成技术方案和 Spec，并等待批准。然后看 Manager 如何拆 Worker，Worker 如何执行，最后看 Gate 和验收报告。

### 演示前检查命令

```bash
bash scripts/check-stack.sh --require-worker --require-chainlit
```

---

## 第 21 页：项目亮点、价值和未来规划

### 页面标题

```text
总结：项目亮点与后续方向
```

### 页面内容

项目亮点：

```text
1. 中文需求到代码交付闭环
2. 技术方案、Spec、部署三重审批
3. Manager Agent 自动拆分 Worker
4. 多 Codex Worker 分阶段并行执行
5. Worker 保存 thread_id，支持续跑
6. Git worktree 隔离代码改动
7. 真实 build/test/acceptance gate 防止假完成
8. artifacts 全流程留痕，支持审计和复盘
9. 批准式部署，安全边界更清楚
```

未来规划：

```text
1. 每个 Worker 独立 worktree，最后自动合并
2. 接入 Gitea/GitHub PR
3. 接入 PR-Agent 自动代码审查
4. 增强 LangGraph 路由
5. 增加 LLM trace 和评估系统
6. 将 acceptance gate 规则配置化
7. 支持更多部署目标
8. 增强权限、认证和团队协作
```

### 讲解话术

> 总结来说，这个项目的价值不是“又做了一个 AI 代码生成器”，而是把 AI 编码纳入软件工程流程。它强调审批、拆分、隔离、追踪、验收和安全部署。后续可以继续向 PR 平台、自动审查、团队协作和生产部署方向发展。

---

## 2. PPT 中建议重点放大的 5 张图

### 图 1：整体架构图

用途：说明项目不是单一应用，而是多层平台。

结构：

```text
Chainlit / Console
-> FastAPI
-> Temporal
-> Codex CLI / Git Worktree / Gate
-> DB / Artifacts
```

### 图 2：完整流程图

用途：说明任务从需求到 completed 的生命周期。

结构：

```text
需求 -> 技术方案审批 -> Spec 审批 -> Worker Plan -> Worker 执行 -> Gate -> 报告
```

### 图 3：多 Worker 拆分图

用途：说明 Manager Agent 如何拆任务。

结构：

```text
Manager Agent
├── data_worker
├── backend_worker
├── frontend_worker
├── infra_docs_worker
└── integration_review_worker
```

### 图 4：Gate 闭环图

用途：说明为什么不会假完成。

结构：

```text
Worker Result
-> Build Gate
-> Test Gate
-> Review Gate
-> Acceptance Gate
-> Deploy Gate
-> completed

任一失败 -> failed
```

### 图 5：Artifacts 留痕图

用途：说明可审计。

结构：

```text
artifacts/<run_id>/
├── spec.md
├── plan.md
├── worker-plan.md
├── codex/workers/*/prompt.md
├── codex/workers/*/events.jsonl
├── logs/build-gate.log
├── logs/test-gate.log
└── acceptance-report.md
```

## 3. 汇报时可以直接背的一分钟版本

> 这个项目是一个 Agentic SDLC Platform，也就是 AI 软件开发生命周期平台。它的目标不是简单调用 AI 写代码，而是把 AI 写代码变成一条工程化流程。用户先输入中文需求，系统会通过 Codex 做需求顾问和技术顾问，技术方案和 Spec 都需要用户批准。批准后，Temporal 工作流会生成实现计划，再由 Manager Agent 拆分成多个 Codex Worker。每个 Worker 有自己的职责、允许路径、依赖关系和 thread_id，并在 Git worktree 里隔离执行。执行过程中平台会保存 prompt、事件日志、stderr、最终输出和改动文件。最后通过 build、test、review、acceptance、deploy gate 做闭环检查，只有全部通过才会生成验收报告并标记 completed。这样可以避免 AI 代码没做完却被误判成功，也支持失败续跑和全过程审计。

## 4. 汇报时可以直接背的三分钟版本

> 这个项目的背景是，现在直接让 AI 写代码虽然很方便，但它缺少工程化控制。比如需求可能没有澄清，技术方案没有审批，单个 AI 会话上下文过长，代码改动不可追踪，构建测试没有真实执行，失败后也不好继续。
>
> 所以我做了 Agentic SDLC Platform。它把 AI 写代码放进软件开发生命周期里。用户可以通过 Chainlit 中文控制台输入需求，系统先让 Codex 做需求顾问和技术顾问。技术方案生成后，平台进入 technical_review，必须用户批准后才继续。然后生成 Spec，进入 spec_waiting，也需要批准。这样可以避免 AI 在需求不清楚时直接写代码。
>
> 批准后，Temporal workflow 会生成 Plan，并让 Manager Agent 把任务拆成多个 Codex Worker。每个 Worker 都有 role、objective、allowed_paths、depends_on 和 thread_id。Temporal 会根据依赖关系分阶段执行，同一层没有依赖冲突的 Worker 可以并行。每个 Worker 底层通过 codex exec 调用 Codex CLI，并保存 prompt、events.jsonl、stderr.log、output.md 和 session.json。
>
> 为了避免 AI 直接污染主目录，平台使用 Git worktree 隔离每次任务的代码改动。为了防止假完成，平台增加了 build、test、review、acceptance 和 deploy gate。只要 Worker 阻塞、没有代码改动、构建失败、测试失败或产品验收失败，任务都会进入 failed，而不是 completed。
>
> 最后，如果需要部署，平台会先生成 deployment-plan.md，等待用户批准部署，再由 Temporal activity 执行 SSH、rsync 或 docker compose。Codex 不直接持有无限制服务器权限。整个过程中，数据库记录 run、step、worker、gate 状态，artifacts 保存 Spec、Plan、Codex 日志和验收报告。因此这个项目的核心价值是让 AI 开发过程可审批、可追踪、可续跑、可测试、可验收、可部署。

## 5. 每页讲解时间建议

如果总时长 20 分钟：

| 页码 | 内容 | 时间 |
| --- | --- | --- |
| 1 | 封面 | 30 秒 |
| 2-3 | 背景和目标 | 2 分钟 |
| 4-5 | 定位和发展过程 | 2 分钟 |
| 6-8 | 架构、技术栈、主流程 | 4 分钟 |
| 9-12 | 入口、API、Temporal、审批 | 4 分钟 |
| 13-16 | Manager、Worker、Codex、Worktree | 4 分钟 |
| 17-19 | Gate、数据留痕、部署安全 | 3 分钟 |
| 20 | 演示流程 | 1 分钟 |
| 21 | 总结和规划 | 1 分钟 |

如果总时长 10 分钟：

| 页码 | 内容 | 时间 |
| --- | --- | --- |
| 1 | 封面 | 20 秒 |
| 2 | 背景痛点 | 1 分钟 |
| 3-4 | 目标和定位 | 1.5 分钟 |
| 6-8 | 架构和流程 | 3 分钟 |
| 13-17 | Worker 和 Gate | 2.5 分钟 |
| 18-21 | 留痕、演示、总结 | 2 分钟 |

## 6. 做 PPT 时的版式建议

### 6.1 风格

建议做成技术产品风格：

```text
背景简洁
颜色克制
多用流程图和架构图
少用大段文字
关键词突出
每页只讲一个核心点
```

### 6.2 配色

建议：

```text
主色：深蓝 / 石墨灰
强调色：青色 / 绿色
警示色：红色 / 橙色
背景：白色或浅灰
```

### 6.3 图形

建议多用：

```text
流程箭头
分层架构图
表格
状态流转图
文件树
模块关系图
```

不要把代码截图堆太多。代码只保留关键片段和路径。

## 7. 答辩可能被问到的问题

### 问题 1：这个项目和直接用 Codex 有什么区别？

回答：

```text
直接用 Codex 是一次会话式写代码。
这个平台是把 Codex 放进 SDLC 流程里。
它增加了需求澄清、审批、任务拆分、worktree 隔离、日志记录、gate 验收和部署审批。
```

### 问题 2：为什么要用 Temporal？

回答：

```text
因为软件开发流程是长流程，不是一个短请求。
里面有等待用户审批、执行 Codex、构建测试、失败恢复和继续执行。
Temporal 适合编排这种有状态、可等待、可恢复的 workflow。
```

### 问题 3：为什么要多 Worker？

回答：

```text
一个 Codex 做完整大项目，容易上下文过长、任务失焦。
多 Worker 可以把任务拆成数据、后端、前端、部署、集成审查等职责。
每个 Worker 的目标更清晰，也可以按依赖关系并行执行。
```

### 问题 4：怎么避免 AI 没做完但显示完成？

回答：

```text
平台增加了失败优先的闭环 gate。
Worker blocked、failed、没产生改动、build 失败、test 失败、acceptance 失败、deploy 失败，都会让 run 进入 failed。
只有所有 gate 通过，才 archive_run 并进入 completed。
```

### 问题 5：Codex 有没有直接服务器权限？

回答：

```text
没有让 Codex 直接无限制控制服务器。
Codex 可以参与生成部署方案，但真实部署命令由 Temporal activity 在用户批准后执行。
部署默认关闭，开启后也需要 approve-deploy。
```

### 问题 6：失败后怎么继续？

回答：

```text
每个 Worker 保存 thread_id 和 session.json。
失败 Worker 可以单独 continue。
如果 Worker 修复后，可以 resume-workers。
如果是 gate 失败，修复后可以 resume-gates。
```

### 问题 7：这个项目目前还有什么不足？

回答：

```text
目前多 Worker 仍然主要共享同一个隔离 worktree。
后续可以升级为每个 Worker 独立 worktree，然后由 integration worker 合并。
另外 PR 平台、PR-Agent 审查、LLM trace、团队权限和验收规则配置化还可以继续增强。
```

