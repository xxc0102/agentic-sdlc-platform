# Birthday Page Deploy Assets

- `.env.example`: HTTP IP 直访的环境变量样板，默认目标为 `http://38.76.205.41/`。
- `compose.yml`: 生日页的独立静态部署编排，只启动一个 `nginx` 静态站点容器。

远端最小发布目录建议保留以下结构：

- `projects/birthday-page/`
- `docker/birthday-page/`
- `nginx/birthday-page/`
- `deploy/birthday-page/`
- `scripts/birthday-page-*.sh`

这样 `docker compose -f deploy/birthday-page/compose.yml up -d --build` 就能独立构建和启动页面。
