# 阳光王者家长端部署说明

本文档只覆盖本仓库中的阳光王者家长端闭环项目部署材料，不覆盖仓库原有 Agentic SDLC 平台。

## 1. 部署边界

- 管理后台：`admin-web/`，通过 Nginx 对外发布。
- 业务后端：`api/`，NestJS + MySQL + Redis。
- 异步处理：`worker/`，消费 Redis 队列与 outbox。
- 数据：`prisma/`、`seed/`、`sql/`。
- 家长端微信小程序：`parent-miniapp/`，不走 Docker，编译后由微信开发者工具/小程序后台发布。

## 2. 本次产出

- 编排文件：[docker-compose.parent-platform.yml](/mnt/d/桌面/养虾一梯队/agentic-sdlc-platform/docker-compose.parent-platform.yml)
- Docker 构建：[docker/parent-platform](/mnt/d/桌面/养虾一梯队/agentic-sdlc-platform/docker/parent-platform)
- Nginx 模板：[nginx/parent-platform/templates/default.conf.template](/mnt/d/桌面/养虾一梯队/agentic-sdlc-platform/nginx/parent-platform/templates/default.conf.template)
- 启停与运维脚本：[scripts/parent-platform-up.sh](/mnt/d/桌面/养虾一梯队/agentic-sdlc-platform/scripts/parent-platform-up.sh) 等
- 环境样板：[.env.parent-platform.example](/mnt/d/桌面/养虾一梯队/agentic-sdlc-platform/.env.parent-platform.example)

## 3. 推荐域名

- 管理后台：`https://admin-parent.example.com`
- 小程序 API：`https://api-parent.example.com`
- OSS 公网域名：`https://oss-parent.example.com`

当前 `compose` 采用单个 Nginx 入口统一暴露，推荐直接把 `SERVER_NAME` 设为 `api-parent.example.com`，同时用该域名承载后台和 API：

- 管理后台入口：`https://api-parent.example.com/`
- 后台接口入口：`https://api-parent.example.com/api/...`
- 小程序接口入口：`https://api-parent.example.com/auth/...`、`/parent/...`、`/tasks/...`

这样做的原因是：

- `admin-web` 代码当前默认调用 `/api/*`。
- `parent-miniapp` 当前代码直接调用 `/auth/*`、`/parent/*`、`/tasks/*` 等根路径。
- Nginx 模板已经同时兼容这两种前缀，避免额外改业务代码。

## 4. 服务器准备

目标服务器：`38.76.205.41`

最低建议：

- 4 vCPU
- 8 GB RAM
- 100 GB SSD
- Ubuntu 22.04 LTS

系统准备：

```bash
sudo timedatectl set-timezone Asia/Shanghai
sudo apt update
sudo apt install -y docker.io docker-compose-plugin nginx certbot
sudo systemctl enable --now docker
```

开放端口：

- `22/tcp`
- `80/tcp`
- `443/tcp`

不建议直接暴露：

- `3306`
- `6379`

默认样板已经把 MySQL/Redis 绑定到 `127.0.0.1`。

## 5. 首次部署

### 5.1 拷贝代码并准备环境

```bash
git clone <your-repo> /srv/sunny-parent
cd /srv/sunny-parent
cp .env.parent-platform.example .env.parent-platform
mkdir -p deploy/parent-platform/certs deploy/parent-platform/acme deploy/parent-platform/backups
```

修改 `.env.parent-platform`：

- `SERVER_NAME`
- `MYSQL_ROOT_PASSWORD`
- `MYSQL_PASSWORD`
- `REDIS_PASSWORD`
- `JWT_ACCESS_SECRET`
- `JWT_REFRESH_SECRET`
- `OSS_*`
- `WECHAT_APP_ID`
- `WECHAT_APP_SECRET`

### 5.2 TLS 证书

手工放证书：

- `deploy/parent-platform/certs/fullchain.pem`
- `deploy/parent-platform/certs/privkey.pem`

或先签发：

```bash
sudo certbot certonly --standalone -d api-parent.example.com
sudo cp /etc/letsencrypt/live/api-parent.example.com/fullchain.pem deploy/parent-platform/certs/fullchain.pem
sudo cp /etc/letsencrypt/live/api-parent.example.com/privkey.pem deploy/parent-platform/certs/privkey.pem
sudo chown $USER:$USER deploy/parent-platform/certs/*.pem
chmod 600 deploy/parent-platform/certs/privkey.pem
```

### 5.3 启动

先启动基础服务：

```bash
bash scripts/parent-platform-up.sh mysql redis
```

执行迁移：

```bash
bash scripts/parent-platform-migrate.sh
```

如需演示数据：

```bash
LOAD_DEMO_SEED=true bash scripts/parent-platform-migrate.sh
```

再启动业务服务：

```bash
bash scripts/parent-platform-up.sh api worker admin-web nginx
```

健康检查：

```bash
bash scripts/parent-platform-healthcheck.sh
```

## 6. 微信小程序 HTTPS、TLS 与白名单约束

上线前必须在微信小程序后台配置真实 HTTPS 域名。当前代码逻辑要求至少配置以下域名：

- `request 合法域名`：`https://api-parent.example.com`
- `uploadFile 合法域名`：如果走 API 透传上传，填 `https://api-parent.example.com`；如果走 OSS 直传，额外填 `https://oss-parent.example.com`
- `downloadFile 合法域名`：如果图片/附件从 OSS 公网域名访问，填 `https://oss-parent.example.com`

强约束：

- 不能使用 IP，必须是备案且可公网访问的 HTTPS 域名。
- 证书必须完整可校验，避免自签证书。
- 建议仅启用 `TLSv1.2` 和 `TLSv1.3`，本仓库 Nginx 模板已经按此配置。
- `parent-miniapp/project.config.json` 中当前 `urlCheck=false` 仅对本地开发工具调试宽松，线上发布仍受微信后台白名单限制。
- `parent-miniapp` 登录页默认允许手工填写接口地址，但正式发布时应固定为生产域名，不应继续让运营人员填 `http://127.0.0.1:3000`。

如果启用微信真实登录而不是 `mock:*`：

- `.env.parent-platform` 中必须填 `WECHAT_APP_ID`、`WECHAT_APP_SECRET`
- 服务器需要可访问微信 `code2Session` 接口
- 小程序 `appid` 需替换 `parent-miniapp/project.config.json` 里的 `touristappid`

## 7. 管理后台与小程序接入

### 管理后台

当前推荐：

- 浏览器访问：`https://api-parent.example.com/`
- `admin-web` 构建变量：`VITE_API_URL=/api`

Nginx 会把 `/api/*` 转发到 `api:3000/*`。

### 家长端小程序

当前小程序运行时会把 `apiBaseUrl` 与接口路径直接拼接，所以生产环境建议：

- `apiBaseUrl = https://api-parent.example.com`

这样可直接命中：

- `/auth/login/wechat`
- `/parent/home`
- `/tasks`
- `/approvals`
- `/feed/posts`
- `/leaderboards/latest`

## 8. 备份与恢复

### 备份

```bash
bash scripts/parent-platform-backup.sh
```

默认输出：

- `deploy/parent-platform/backups/mysql-<timestamp>.sql.gz`
- `deploy/parent-platform/backups/redis-<timestamp>.rdb`

建议：

- 每日全量 MySQL 备份一次
- Redis 每日备份一次，且保留 AOF
- 备份文件同步到异地对象存储

### 恢复

```bash
bash scripts/parent-platform-restore.sh deploy/parent-platform/backups/mysql-20260518-010000.sql.gz
```

同时恢复 Redis：

```bash
bash scripts/parent-platform-restore.sh \
  deploy/parent-platform/backups/mysql-20260518-010000.sql.gz \
  deploy/parent-platform/backups/redis-20260518-010000.rdb
```

恢复前建议：

1. `bash scripts/parent-platform-down.sh`
2. 备份当前库
3. 确认恢复点
4. 恢复完成后重新启动并做健康检查

## 9. 日志查看

实时日志：

```bash
bash scripts/parent-platform-logs.sh
bash scripts/parent-platform-logs.sh api
bash scripts/parent-platform-logs.sh worker
bash scripts/parent-platform-logs.sh nginx
```

快速诊断：

- `api` 反复重启：优先检查 `PARENT_PLATFORM_DATABASE_URL`、`JWT_*`、`OSS_*`
- `worker` 不消费：优先检查 `REDIS_URL`、`WORKER_CONCURRENCY`
- `nginx` 502：先确认 `api` 健康，再确认 `admin-web` 已成功构建
- 小程序上传失败：同时检查 `OSS_PUBLIC_BASE_URL` 和微信 `uploadFile` 合法域名

## 10. 回滚

建议每次发布都打镜像 tag，例如：

- `sunny-parent-api:2026-05-18.1`
- `sunny-parent-worker:2026-05-18.1`
- `sunny-parent-admin-web:2026-05-18.1`

当前 compose 默认使用本地构建。如果要做严格版本回滚，建议把镜像推到私有仓库并把 compose 切为固定 tag。

最小回滚流程：

1. 保留当前备份：`bash scripts/parent-platform-backup.sh`
2. 切回上一个镜像/tag 或上一个 commit
3. `bash scripts/parent-platform-up.sh api worker admin-web nginx`
4. `bash scripts/parent-platform-healthcheck.sh`

如果数据库 schema 已前移且不兼容，不能只回滚代码，必须同时恢复数据库备份。

## 11. 排障清单

### Nginx 启动失败

通常是证书缺失：

- `deploy/parent-platform/certs/fullchain.pem`
- `deploy/parent-platform/certs/privkey.pem`

### API 启动失败

常见原因：

- MySQL 未就绪
- `.env.parent-platform` 没有 `JWT_ACCESS_SECRET`
- `PARENT_PLATFORM_DATABASE_URL` 指向错误库

### Worker 启动失败

常见原因：

- `REDIS_URL` 不可达
- Redis 密码不一致
- `api` 还没写入需要的数据结构

### 小程序真机能开、本地可用、线上报网络错误

优先检查：

- 微信后台合法域名是否填写
- 域名证书链是否完整
- 是否误填成 HTTP 或 IP
- OSS 域名是否同时加入上传/下载白名单

## 12. 当前限制

这批部署材料没有改动 `api/**`、`worker/**`、`admin-web/**` 源码，因此：

- Nginx 路由已兼容当前前后端的路径差异
- Docker 构建已通过 `docker/parent-platform/*.tsconfig.json` 规避 `.ts` import 问题
- 但整套镜像的完整业务启动验证仍依赖其他 worker 产出的真实接口与数据库数据一致性

建议在所有 worker 合并后，再在目标服务器做一次完整联调。
