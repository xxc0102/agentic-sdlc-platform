# Parent Platform Deploy Assets

- `certs/`: 生产 TLS 证书目录，放 `fullchain.pem` 和 `privkey.pem`。
- `acme/`: 如需用 certbot webroot 签发，可把验证文件放这里。
- `backups/`: 备份脚本默认输出目录。

这些目录用于 `docker-compose.parent-platform.yml`，不会被自动填充敏感文件。
