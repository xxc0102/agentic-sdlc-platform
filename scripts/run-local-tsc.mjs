import { access } from "node:fs/promises";
import { constants } from "node:fs";
import { spawn } from "node:child_process";
import path from "node:path";
import process from "node:process";

const [, , tsconfigArg, projectName = "project"] = process.argv;

if (!tsconfigArg) {
  console.error("usage: node scripts/run-local-tsc.mjs <tsconfig-path> [project-name]");
  process.exit(1);
}

const workspaceRoot = path.resolve(import.meta.dirname, "..");
const tscPath = path.join(
  workspaceRoot,
  "admin-web",
  "node_modules",
  ".bin",
  process.platform === "win32" ? "tsc.cmd" : "tsc",
);
const tsconfigPath = path.resolve(workspaceRoot, tsconfigArg);

try {
  await access(tscPath, constants.X_OK);
} catch {
  console.error(
    [
      `[${projectName}:typecheck] missing TypeScript compiler.`,
      "Expected admin-web/node_modules/.bin/tsc to exist.",
      "Run `pnpm install --frozen-lockfile` in admin-web first, then rerun the typecheck command.",
    ].join(" "),
  );
  process.exit(1);
}

const child = spawn(tscPath, ["-p", tsconfigPath, "--noEmit"], {
  cwd: workspaceRoot,
  stdio: "inherit",
});

child.on("exit", (code, signal) => {
  if (signal) {
    process.kill(process.pid, signal);
    return;
  }
  process.exit(code ?? 1);
});
