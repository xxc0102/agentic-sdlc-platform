/*
  Seed entrypoint for the parent-platform Prisma schema.

  Usage after wiring a Node package around the root Prisma directory:
    1. export PARENT_PLATFORM_DATABASE_URL="mysql://user:pass@127.0.0.1:3306/parent_platform"
    2. prisma db execute --file seed/parent-platform-seed.sql --schema prisma/schema.prisma

  This file intentionally stays thin because the current worker is constrained to
  `prisma/**`, `migrations/**`, `sql/**`, and `seed/**`. The canonical seed data
  lives in `seed/parent-platform-seed.sql`, which is directly usable for Docker
  bootstrap and easier to diff in multi-worker delivery.
*/

console.log(
  [
    "Parent platform seed source:",
    "  seed/parent-platform-seed.sql",
    "",
    "Recommended apply command:",
    "  prisma db execute --file seed/parent-platform-seed.sql --schema prisma/schema.prisma",
  ].join("\n"),
);
