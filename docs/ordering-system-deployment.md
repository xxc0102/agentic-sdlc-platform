# 点餐系统 Docker 部署说明

## 范围

本交付面向当前仓库中的点餐核心模块，覆盖以下容器与启动流程：

- `mysql`
- `redis`
- `api`
- `admin-web`
- `nginx`
- `migrate` 一次性迁移/seed 工具容器

本仓库的点餐模块复用了根目录 `prisma/schema.prisma` 与 `prisma/migrations/`。其中 `202605180003_coffee_ordering_core` 已包含门店、桌号、分类、商品、规格、订单、支付、退款、状态日志等核心表结构。虽然变量名仍然叫 `PARENT_PLATFORM_DATABASE_URL`，但这就是当前真实 Prisma schema 的约定，部署时必须保留。

## 目录

- 编排文件：[docker-compose.ordering-system.yml](/mnt/d/桌面/养虾一梯队/agentic-sdlc-platform/docker-compose.ordering-system.yml)
- 环境样板：[deploy/ordering-system/.env.example](/mnt/d/桌面/养虾一梯队/agentic-sdlc-platform/deploy/ordering-system/.env.example)
- Nginx 模板：[nginx/ordering-system/templates/default.http.conf.template](/mnt/d/桌面/养虾一梯队/agentic-sdlc-platform/nginx/ordering-system/templates/default.http.conf.template)
- API 镜像：[api/Dockerfile](/mnt/d/桌面/养虾一梯队/agentic-sdlc-platform/api/Dockerfile)
- 前端镜像：[admin-web/Dockerfile](/mnt/d/桌面/养虾一梯队/agentic-sdlc-platform/admin-web/Dockerfile)
- 启动脚本：`bash scripts/ordering-system-up.sh`
- 迁移脚本：`bash scripts/ordering-system-migrate.sh`
- 健康检查：`bash scripts/ordering-system-healthcheck.sh`
- 冒烟脚本：`bash scripts/ordering-system-smoke.sh`

## 首次部署

1. 准备环境文件。

```bash
cp deploy/ordering-system/.env.example deploy/ordering-system/.env
```

2. 按需修改端口、域名、密码、JWT、OSS 等变量。

3. 启动完整栈。

```bash
bash scripts/ordering-system-up.sh
```

脚本会按顺序执行：

1. 先启动 `mysql` 与 `redis`
2. 再运行 `migrate` 容器执行 `prisma migrate deploy`
3. 如果 `LOAD_DEMO_SEED=true`，则在数据库中不存在 `coffee.admin` 时自动导入 `seed/parent-platform-seed.sql`
4. 最后启动 `api`、`admin-web`、`nginx`
5. 自动执行一次 `/health` 与 `/api/health` 健康检查

## 环境变量

最关键的变量如下，完整清单以 `deploy/ordering-system/.env.example` 为准。

- `ORDERING_BASE_URL`：运维脚本访问入口，默认 `http://127.0.0.1:8080`
- `ORDERING_SERVER_NAME`：Nginx `server_name`
- `ORDERING_ENABLE_TLS`：是否启用 HTTPS 模板。`true` 时需准备证书
- `ORDERING_HTTP_PORT_BIND`：Nginx HTTP 宿主机绑定端口，默认 `8080`
- `ORDERING_HTTPS_PORT_BIND`：Nginx HTTPS 宿主机绑定端口，默认 `8443`
- `ORDERING_MYSQL_*`：MySQL 库名、账号、密码、宿主机端口
- `ORDERING_REDIS_*`：Redis 密码与宿主机端口
- `ORDERING_JWT_*`：后台和点餐管理员登录令牌配置
- `ORDERING_ADMIN_WEB_*`：前端构建版本号、API 基路径、锁屏密钥
- `LOAD_DEMO_SEED`：是否自动导入演示数据
- `ORDERING_DEMO_SEED_SENTINEL_USERNAME`：判断 demo seed 是否已导入的账号名，默认 `coffee.admin`

## 演示数据

当 `LOAD_DEMO_SEED=true` 且库内不存在 `coffee.admin` 时，脚本会自动导入演示数据。默认演示账号如下：

- 后台管理员兼门店管理员：`coffee.admin`
- 密码：`123456`
- 门店：`一号码头咖啡`

Seed 已包含：

- 门店、桌号、分类、商品、规格
- 取餐号日序列与样例订单
- 虚拟支付、退款、状态日志数据

再次执行迁移脚本时，如果已存在 `coffee.admin`，seed 会自动跳过，避免重复插入。

## TLS 说明

启用 HTTPS 时：

1. 把证书放到 `deploy/ordering-system/certs/fullchain.pem` 与 `deploy/ordering-system/certs/privkey.pem`
2. 把 `ORDERING_ENABLE_TLS` 改为 `true`
3. 视服务器情况把 `ORDERING_HTTP_PORT_BIND` 和 `ORDERING_HTTPS_PORT_BIND` 调整为 `0.0.0.0:80` 与 `0.0.0.0:443`

证书续期 webroot 目录已预留为 `deploy/ordering-system/acme/`。

## 运维命令

```bash
bash scripts/ordering-system-up.sh
bash scripts/ordering-system-down.sh
bash scripts/ordering-system-migrate.sh
bash scripts/ordering-system-logs.sh
bash scripts/ordering-system-healthcheck.sh
bash scripts/ordering-system-smoke.sh
```

查看单个服务日志：

```bash
bash scripts/ordering-system-logs.sh api
```

## 对外入口

- 管理后台首页：`/`
- 统一健康检查：`/health`
- 代理后的 API 健康检查：`/api/health`
- 后台兼容登录：`/api/auth/login`
- 点餐管理员登录：`/coffee/auth/login`

Nginx 已同时保留：

- `/api/*`
- `/auth/*`
- `/coffee/*`
- `/uploads/*`

这样既能支持当前 `admin-web` 的 `/api/*` 调用，也能直接暴露点餐模块本身的 `/coffee/*` 接口。

## 备注

- `admin-web` 构建上下文是 `admin-web/`，会使用 [admin-web/.dockerignore](/mnt/d/桌面/养虾一梯队/agentic-sdlc-platform/admin-web/.dockerignore)。
- `api` 镜像为了复制 `shared-contracts/`、`prisma/`、`seed/` 与 `scripts/build-api.mjs`，构建上下文仍然是仓库根目录。
- 当前未实现打印功能，因此部署层未接入任何打印机服务或驱动。
