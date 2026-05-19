import { spawnSync } from "node:child_process";
import { createRequire } from "node:module";

const require = createRequire(import.meta.url);
const { PrismaClient } = require("/app/api/node_modules/@prisma/client");
const prisma = new PrismaClient();
const sentinelUsername = process.env.DEMO_SEED_SENTINEL_USERNAME ?? "coffee.admin";

try {
  const existing = await prisma.account.count({
    where: { username: sentinelUsername },
  });

  if (existing > 0) {
    console.log(`[migrate] demo seed skipped because ${sentinelUsername} already exists`);
    process.exit(0);
  }

  console.log("[migrate] loading seed/parent-platform-seed.sql");
  const result = spawnSync(
    "npx",
    [
      "prisma",
      "db",
      "execute",
      "--file",
      "/app/seed/parent-platform-seed.sql",
      "--schema",
      "/app/prisma/schema.prisma",
    ],
    {
      stdio: "inherit",
    },
  );

  if (result.status !== 0) {
    process.exit(result.status ?? 1);
  }
} finally {
  await prisma.$disconnect();
}
