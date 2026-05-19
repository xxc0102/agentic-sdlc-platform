# Ordering System Deploy Assets

- Environment template: `deploy/ordering-system/.env.example`
- TLS certificates: `deploy/ordering-system/certs/`
- ACME webroot: `deploy/ordering-system/acme/`
- Backups: `deploy/ordering-system/backups/`

Recommended bootstrap:

```bash
cp deploy/ordering-system/.env.example deploy/ordering-system/.env
bash scripts/ordering-system-up.sh
```
