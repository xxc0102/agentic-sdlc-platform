FROM node:20-alpine AS build

WORKDIR /app

COPY projects/birthday-page/package*.json ./

RUN if [ -f package-lock.json ]; then npm ci; else npm install; fi

COPY projects/birthday-page/ ./

RUN npm run build

FROM nginx:1.27-alpine

RUN apk add --no-cache bash gettext

COPY nginx/birthday-page/templates/default.http.conf.template /etc/nginx/birthday-templates/default.http.conf.template
COPY docker/birthday-page/entrypoint/20-render-config.sh /docker-entrypoint.d/20-render-config.sh
COPY --from=build /app/dist /usr/share/nginx/html

RUN chmod +x /docker-entrypoint.d/20-render-config.sh

EXPOSE 80

HEALTHCHECK --interval=30s --timeout=3s --start-period=10s --retries=3 \
  CMD wget -qO- http://127.0.0.1/health >/dev/null || exit 1
