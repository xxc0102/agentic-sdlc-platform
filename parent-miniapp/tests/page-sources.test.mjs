import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";

const rootDir = path.resolve(import.meta.dirname, "..");

test("page TypeScript sources are not shadowed by scaffolded JavaScript stubs", () => {
  const shadowedPages = [];

  for (const pageName of fs.readdirSync(path.join(rootDir, "pages"))) {
    const pageDir = path.join(rootDir, "pages", pageName);
    if (!fs.statSync(pageDir).isDirectory()) {
      continue;
    }

    const tsPath = path.join(pageDir, "index.ts");
    const jsPath = path.join(pageDir, "index.js");
    if (!fs.existsSync(tsPath) || !fs.existsSync(jsPath)) {
      continue;
    }

    const jsSource = fs.readFileSync(jsPath, "utf8");
    const isScaffoldStub =
      jsSource.includes("页面的初始数据") &&
      jsSource.includes("onLoad(options)") &&
      !jsSource.includes("handleLogin") &&
      !jsSource.includes("import ");

    if (isScaffoldStub) {
      shadowedPages.push(path.relative(rootDir, jsPath));
    }
  }

  assert.deepEqual(shadowedPages, []);
});
