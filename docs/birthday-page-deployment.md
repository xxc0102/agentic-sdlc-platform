# 生日快乐炫酷网页部署说明

## 范围

本交付只覆盖生日祝福单页的静态部署资产，目标访问方式固定为：

- `http://38.76.205.41/`

部署形态：

- `Vite` 构建静态资源
- `Docker` 多阶段构建
- `Nginx` 容器托管静态文件
- 宿主机直接暴露 `80/tcp`，通过服务器 IP 直访

## 本次产出

- Docker 构建：[docker/birthday-page/Dockerfile](/mnt/d/桌面/养虾一梯队/agentic-sdlc-platform/docker/birthday-page/Dockerfile)
- Nginx 模板：[nginx/birthday-page/templates/default.http.conf.template](/mnt/d/桌面/养虾一梯队/agentic-sdlc-platform/nginx/birthday-page/templates/default.http.conf.template)
- 部署目录：[deploy/birthday-page](/mnt/d/桌面/养虾一梯队/agentic-sdlc-platform/deploy/birthday-page)
- 启停脚本：[scripts/birthday-page-up.sh](/mnt/d/桌面/养虾一梯队/agentic-sdlc-platform/scripts/birthday-page-up.sh)
- 远端发布脚本：[scripts/birthday-page-remote-deploy.sh](/mnt/d/桌面/养虾一梯队/agentic-sdlc-platform/scripts/birthday-page-remote-deploy.sh)

## 构建来源

容器镜像会读取前端源码目录：

- `projects/birthday-page/`

这个目录不在本次 ops 改动范围内，但部署构建依赖它存在，且需要包含最终前端 worker 提交的页面源码。

## 服务器目录约定

推荐在 `38.76.205.41` 上使用以下最小发布目录：

```text
/opt/birthday-page/release
├── projects/birthday-page
├── docker/birthday-page
├── nginx/birthday-page
├── deploy/birthday-page
└── scripts/birthday-page-*.sh
```

其中：

- `deploy/birthday-page/.env`：运行时变量
- `deploy/birthday-page/compose.yml`：容器编排
- `projects/birthday-page/`：Vite 静态站源码

## 服务器准备

目标服务器：`38.76.205.41`

建议环境：

- Ubuntu 22.04 LTS
- 已安装 `docker`、`docker compose plugin`、`rsync`、`curl`
- 防火墙放行 `80/tcp`

一次性准备命令：

```bash
sudo timedatectl set-timezone Asia/Shanghai
sudo apt update
sudo apt install -y docker.io docker-compose-plugin rsync curl
sudo systemctl enable --now docker
sudo mkdir -p /opt/birthday-page/release
sudo ufw allow 80/tcp
```

## 首次部署

1. 准备环境文件。

```bash
cp deploy/birthday-page/.env.example deploy/birthday-page/.env
```

2. 如有需要，修改以下变量：

- `BIRTHDAY_BASE_URL`：默认 `http://38.76.205.41`
- `BIRTHDAY_HTTP_PORT_BIND`：默认 `0.0.0.0:80`
- `BIRTHDAY_DEPLOY_SSH_USER`
- `BIRTHDAY_DEPLOY_SSH_PORT`
- `BIRTHDAY_REMOTE_DEPLOY_ROOT`

3. 从当前仓库执行远端发布。

```bash
bash scripts/birthday-page-remote-deploy.sh
```

脚本会：

1. 通过 `ssh + rsync` 把最小发布目录同步到 `38.76.205.41`
2. 在远端执行 `docker compose up -d --build`
3. 自动检查 `http://38.76.205.41/health`
4. 自动检查 `http://38.76.205.41/`

## 服务器本机运维

如果已经在服务器上进入 `/opt/birthday-page/release`，可直接执行：

```bash
ENV_FILE=deploy/birthday-page/.env bash scripts/birthday-page-up.sh
ENV_FILE=deploy/birthday-page/.env bash scripts/birthday-page-down.sh
ENV_FILE=deploy/birthday-page/.env bash scripts/birthday-page-logs.sh
ENV_FILE=deploy/birthday-page/.env bash scripts/birthday-page-healthcheck.sh
```

## 对外入口

- 首页：`http://38.76.205.41/`
- 健康检查：`http://38.76.205.41/health`

Nginx 对静态资源做了两类处理：

- `/assets/*`：强缓存 30 天
- 其他路径：回退到 `index.html`，确保单页路由和刷新可用

## 注意事项

- 当前生日页通过 CDN 加载 `Three.js` 与 `GSAP`。服务器本身不需要访问 CDN，但访问者浏览器需要能连通 `jsdelivr`。
- 当前部署方案默认只走 HTTP IP 直访，不包含域名、TLS 或反向代理到其他业务。
- 如果服务器本身已经有其他服务占用 `80/tcp`，需要先腾出端口，或把 `BIRTHDAY_HTTP_PORT_BIND` 改成别的宿主机端口。
