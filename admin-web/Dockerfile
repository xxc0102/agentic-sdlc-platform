FROM node:24-bookworm-slim AS deps
WORKDIR /app

COPY admin-web/package.json admin-web/pnpm-lock.yaml ./

RUN corepack enable && pnpm install --frozen-lockfile

FROM node:24-bookworm-slim AS build
WORKDIR /app

COPY --from=deps /app/node_modules ./node_modules
COPY admin-web ./
COPY shared-contracts ../shared-contracts

ARG VITE_VERSION=2026.05.18
ARG VITE_PORT=80
ARG VITE_BASE_URL=/
ARG VITE_API_URL=/api
ARG VITE_API_PROXY_URL=http://api:3000
ARG VITE_USE_MOCK=false
ARG VITE_USE_GZIP=true
ARG VITE_USE_CDN=false
ARG VITE_WITH_CREDENTIALS=false
ARG VITE_ACCESS_MODE=backend
ARG VITE_LOCK_ENCRYPT_KEY=replace-with-lock-key
ARG VITE_OPEN_ROUTE_INFO=false

ENV VITE_VERSION=${VITE_VERSION}
ENV VITE_PORT=${VITE_PORT}
ENV VITE_BASE_URL=${VITE_BASE_URL}
ENV VITE_API_URL=${VITE_API_URL}
ENV VITE_API_PROXY_URL=${VITE_API_PROXY_URL}
ENV VITE_USE_MOCK=${VITE_USE_MOCK}
ENV VITE_USE_GZIP=${VITE_USE_GZIP}
ENV VITE_USE_CDN=${VITE_USE_CDN}
ENV VITE_WITH_CREDENTIALS=${VITE_WITH_CREDENTIALS}
ENV VITE_ACCESS_MODE=${VITE_ACCESS_MODE}
ENV VITE_LOCK_ENCRYPT_KEY=${VITE_LOCK_ENCRYPT_KEY}
ENV VITE_OPEN_ROUTE_INFO=${VITE_OPEN_ROUTE_INFO}

RUN corepack enable && pnpm build

FROM nginx:1.27-alpine AS runtime
WORKDIR /usr/share/nginx/html

COPY --from=build /app/dist ./

EXPOSE 80
