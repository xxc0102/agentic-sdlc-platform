#!/usr/bin/env bash
set -euo pipefail

: "${ENABLE_TLS:=false}"
: "${NGINX_SERVER_NAME:=_}"
: "${NGINX_TLS_CERT_PATH:=/etc/nginx/certs/fullchain.pem}"
: "${NGINX_TLS_KEY_PATH:=/etc/nginx/certs/privkey.pem}"
: "${ADMIN_WEB_UPSTREAM:=admin-web:80}"
: "${API_UPSTREAM:=api:3000}"

template="/etc/nginx/ordering-templates/default.http.conf.template"
if [[ "${ENABLE_TLS,,}" == "true" ]]; then
  template="/etc/nginx/ordering-templates/default.https.conf.template"
fi

envsubst '${NGINX_SERVER_NAME} ${NGINX_TLS_CERT_PATH} ${NGINX_TLS_KEY_PATH} ${ADMIN_WEB_UPSTREAM} ${API_UPSTREAM}' \
  < "${template}" \
  > /etc/nginx/conf.d/default.conf
