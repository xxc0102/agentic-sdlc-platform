#!/usr/bin/env bash
set -euo pipefail

: "${NGINX_SERVER_NAME:=_}"
: "${NGINX_TLS_CERT_PATH:=/etc/nginx/certs/fullchain.pem}"
: "${NGINX_TLS_KEY_PATH:=/etc/nginx/certs/privkey.pem}"
: "${ADMIN_WEB_UPSTREAM:=admin-web:80}"
: "${API_UPSTREAM:=api:3000}"
: "${ENABLE_TLS:=true}"

envsubst '${NGINX_SERVER_NAME} ${NGINX_TLS_CERT_PATH} ${NGINX_TLS_KEY_PATH} ${ADMIN_WEB_UPSTREAM} ${API_UPSTREAM} ${ENABLE_TLS}' \
  < /etc/nginx/templates/default.conf.template \
  > /etc/nginx/conf.d/default.conf
