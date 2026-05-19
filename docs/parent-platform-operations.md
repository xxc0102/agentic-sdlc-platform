# 阳光王者家长端运维速查

## 常用命令

```bash
cp .env.parent-platform.example .env.parent-platform
bash scripts/parent-platform-up.sh mysql redis
bash scripts/parent-platform-migrate.sh
bash scripts/parent-platform-up.sh api worker admin-web nginx
bash scripts/parent-platform-healthcheck.sh
```

停止：

```bash
bash scripts/parent-platform-down.sh
```

日志：

```bash
bash scripts/parent-platform-logs.sh api
bash scripts/parent-platform-logs.sh worker
bash scripts/parent-platform-logs.sh nginx
```

## 备份恢复

```bash
bash scripts/parent-platform-backup.sh
bash scripts/parent-platform-restore.sh <mysql.sql.gz> [redis.rdb]
```

## 生产检查点

- `SERVER_NAME` 已解析到 `38.76.205.41`
- 80/443 已放通
- `fullchain.pem` 与 `privkey.pem` 已放到 `deploy/parent-platform/certs/`
- 微信小程序后台已配置 `request/uploadFile/downloadFile` 合法域名
- `.env.parent-platform` 中的 `WECHAT_APP_ID/WECHAT_APP_SECRET` 已填真实值
- `OSS_PUBLIC_BASE_URL` 与微信下载域名一致
