# 批准后远程部署流程

## 当前定位

平台现在支持一条安全边界更清楚的部署链路：

```text
Codex 生成/补齐部署方案
-> Temporal 生成 deployment-plan.md
-> 用户批准部署
-> Temporal activity 执行 SSH / rsync / docker compose
-> 记录部署 gate 和日志
```

Codex 不直接持有无限制服务器执行权。真实远程命令只在 `DEPLOY_ENABLED=true` 且任务进入 `deploy_waiting` 后，由你点击“批准部署”或输入 `批准部署` 才会执行。

## 默认目标服务器

默认配置指向 `/mnt/d/桌面/服务器.md` 里这台香港服务器：

```text
Host: 185.197.30.147
SSH user: root
SSH port: 16525
Base path: /opt/agentic-deployments
Public base URL: http://185.197.30.147
Public port: 10000
Container port: 8080
```

服务器文档里的敏感凭据不会写入 artifacts、README、日志或 GitHub。

## 配置

本地默认仍然关闭真实部署：

```env
DEPLOY_ENABLED=false
DEPLOY_REQUIRE_APPROVAL=true
DEPLOY_SERVER_DOC=/mnt/d/桌面/服务器.md
DEPLOY_TARGET_HOST=185.197.30.147
DEPLOY_TARGET_PORT=16525
DEPLOY_TARGET_USER=root
DEPLOY_SSH_KEY=
DEPLOY_BASE_PATH=/opt/agentic-deployments
DEPLOY_PUBLIC_BASE_URL=http://185.197.30.147
DEPLOY_PUBLIC_PORT=10000
DEPLOY_CONTAINER_PORT=8080
DEPLOY_HEALTH_PATH=/health
DEPLOY_TIMEOUT_SECONDS=900
```

要启用真实部署，需要把运行环境里的 `DEPLOY_ENABLED` 改为 `true`，配置可用的 `DEPLOY_SSH_KEY` 或服务器 SSH 默认身份，然后重启 API 和 Worker。

## 使用方式

创建任务时可以写：

```text
创建一个点餐系统，完成后部署到香港服务器。
服务器信息使用 /mnt/d/桌面/服务器.md 中 185.197.30.147 这台。
部署前必须让我批准。
```

当任务完成 build/test/review 后，状态会进入：

```text
deploy_waiting
```

此时可以：

```text
批准部署
```

或调用 API：

```bash
curl -X POST http://127.0.0.1:8000/api/runs/<run_id>/approve-deploy \
  -H 'Content-Type: application/json' \
  -d '{"feedback":"批准部署到香港服务器"}'
```

拒绝部署：

```text
拒绝部署 暂时不部署，先确认端口
```

## 输出文件

每次运行会生成：

```text
artifacts/<run_id>/deployment-plan.md
artifacts/<run_id>/logs/deploy-gate.log
artifacts/<run_id>/logs/deploy-command-*.stdout.log
artifacts/<run_id>/logs/deploy-command-*.stderr.log
```

部署关闭时，`deploy-gate.log` 会记录 no-op，不会连接服务器。
