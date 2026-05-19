#!/usr/bin/env bash
set -euo pipefail

: "${NGINX_SERVER_NAME:=_}"

envsubst '${NGINX_SERVER_NAME}' \
  < /etc/nginx/birthday-templates/default.http.conf.template \
  > /etc/nginx/conf.d/default.conf
