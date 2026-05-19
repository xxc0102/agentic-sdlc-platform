import { mkdir, readFile, rm, writeFile } from "node:fs/promises";
import path from "node:path";
import process from "node:process";
import { createRequire } from "node:module";

const workspaceRoot = path.resolve(import.meta.dirname, "..");
const require = createRequire(import.meta.url);

function resolveTypeScriptModule() {
  const candidates = [
    path.join(workspaceRoot, "api", "node_modules", "typescript"),
    path.join(workspaceRoot, "admin-web", "node_modules", "typescript"),
    path.join(workspaceRoot, "worker", "node_modules", "typescript"),
  ];

  for (const candidate of candidates) {
    try {
      return require(candidate);
    } catch {}
  }

  console.error(
    [
      "[api:build] missing TypeScript compiler.",
      "Expected one of api/node_modules/typescript or admin-web/node_modules/typescript to exist.",
      "Run `npm install` in api or `pnpm install --frozen-lockfile` in admin-web first, then rerun `npm run build`.",
    ].join(" "),
  );
  process.exit(1);
}

const ts = resolveTypeScriptModule();
const distRoot = path.join(workspaceRoot, "api", "dist");
const sourceRoots = [
  path.join(workspaceRoot, "api", "src"),
  path.join(workspaceRoot, "shared-contracts", "src"),
];

async function collectTsFiles(dir) {
  const entries = await import("node:fs/promises").then(({ readdir }) =>
    readdir(dir, { withFileTypes: true }),
  );
  const files = [];
  for (const entry of entries) {
    const fullPath = path.join(dir, entry.name);
    if (entry.isDirectory()) {
      files.push(...(await collectTsFiles(fullPath)));
      continue;
    }
    if (entry.isFile() && fullPath.endsWith(".ts")) {
      files.push(fullPath);
    }
  }
  return files;
}

function rewriteRelativeTsImports(source) {
  return source
    .replace(/(from\s*["'])(\.\.?\/[^"']+)\.ts(["'])/g, "$1$2.js$3")
    .replace(/(import\s*\(\s*["'])(\.\.?\/[^"']+)\.ts(["']\s*\))/g, "$1$2.js$3");
}

function transpile(sourceText, fileName) {
  return ts.transpileModule(rewriteRelativeTsImports(sourceText), {
    compilerOptions: {
      target: ts.ScriptTarget.ES2022,
      module: ts.ModuleKind.ES2022,
      moduleResolution: ts.ModuleResolutionKind.NodeNext,
      experimentalDecorators: true,
      emitDecoratorMetadata: true,
      sourceMap: true,
      inlineSources: true,
      esModuleInterop: false,
      importsNotUsedAsValues: ts.ImportsNotUsedAsValues.Remove,
      newLine: ts.NewLineKind.LineFeed,
    },
    fileName,
  });
}

async function buildOne(filePath) {
  const relativePath = path.relative(workspaceRoot, filePath);
  const outputPath = path.join(distRoot, relativePath).replace(/\.ts$/, ".js");
  const mapPath = `${outputPath}.map`;
  const sourceText = await readFile(filePath, "utf8");
  const transpiled = transpile(sourceText, filePath);

  await mkdir(path.dirname(outputPath), { recursive: true });
  await writeFile(outputPath, transpiled.outputText, "utf8");
  if (transpiled.sourceMapText) {
    await writeFile(mapPath, transpiled.sourceMapText, "utf8");
  }
}

await rm(distRoot, { recursive: true, force: true });

for (const sourceRoot of sourceRoots) {
  const files = await collectTsFiles(sourceRoot);
  for (const filePath of files) {
    await buildOne(filePath);
  }
}

await mkdir(distRoot, { recursive: true });
await writeFile(path.join(distRoot, "package.json"), '{\n  "type": "module"\n}\n', "utf8");

console.log(`[api:build] transpiled ${sourceRoots.length} source roots into ${distRoot}`);
