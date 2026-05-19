import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = dirname(fileURLToPath(import.meta.url));

test("coffee order payment record stores the operating account", () => {
  const source = readFileSync(resolve(__dirname, "../src/coffee/coffee.service.ts"), "utf8");
  const createOrderBlock = source.slice(source.indexOf("async createOrder("), source.indexOf("async listQueue("));

  assert.match(createOrderBlock, /operatedByAccount:\s*{\s*connect:\s*{\s*id:\s*fromIdString\(user\.accountId\)/);
});
