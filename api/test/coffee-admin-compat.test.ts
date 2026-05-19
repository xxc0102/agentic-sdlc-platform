import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = dirname(fileURLToPath(import.meta.url));

test("coffee admin compat controller exposes admin-web coffee endpoints", () => {
  const source = readFileSync(resolve(__dirname, "../src/coffee/coffee.controller.ts"), "utf8");
  const compatClass = source.slice(source.indexOf('@Controller("api/coffee")'));

  for (const route of [
    '@Get("cashier/catalog")',
    '@Post("orders/preview")',
    '@Post("orders")',
    '@Get("orders/queue")',
    '@Get("orders")',
    '@Get("orders/:orderId")',
    '@Post("orders/status")',
    '@Get("categories")',
    '@Get("spec-groups")',
  ]) {
    assert.ok(compatClass.includes(route), `missing compat route ${route}`);
  }
});
