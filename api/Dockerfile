FROM node:24-bookworm-slim AS deps
WORKDIR /app

RUN apt-get update -y \
  && apt-get install -y --no-install-recommends openssl ca-certificates \
  && rm -rf /var/lib/apt/lists/*

COPY api/package*.json ./api/
COPY prisma ./prisma

RUN cd api && npm ci
RUN cd api && npx prisma generate --schema /app/prisma/schema.prisma

FROM node:24-bookworm-slim AS build
WORKDIR /app

COPY --from=deps /app/api/node_modules ./api/node_modules
COPY api ./api
COPY prisma ./prisma
COPY shared-contracts ./shared-contracts
COPY scripts/build-api.mjs ./scripts/build-api.mjs

RUN cd api && npm run build

FROM node:24-bookworm-slim AS prod-deps
WORKDIR /app

COPY --from=deps /app/api ./api

RUN cd api && npm prune --omit=dev

FROM node:24-bookworm-slim AS tools
WORKDIR /app

ENV NODE_ENV=development

RUN apt-get update -y \
  && apt-get install -y --no-install-recommends openssl ca-certificates \
  && rm -rf /var/lib/apt/lists/*

COPY --from=deps /app/api ./api
COPY prisma ./prisma
COPY seed ./seed
COPY docker/ordering-system ./docker/ordering-system

ENTRYPOINT ["/bin/bash", "/app/docker/ordering-system/migrate-entrypoint.sh"]

FROM node:24-bookworm-slim AS runtime
WORKDIR /app

ENV NODE_ENV=production

RUN apt-get update -y \
  && apt-get install -y --no-install-recommends openssl ca-certificates \
  && rm -rf /var/lib/apt/lists/*

COPY --from=prod-deps /app/api/node_modules ./api/node_modules
COPY --from=build /app/api/dist ./api/dist

EXPOSE 3000
CMD ["node", "api/dist/api/src/main.js"]
