# Codex Sub2API 运行配置

本项目现在默认使用 `D:\桌面\服务器.md` 里的 Sub2API 作为真实 `codex exec` 调用入口。

## 配置来源

脚本读取：

- `OpenAI 兼容 API`：例如 `http://38.76.205.41:8080/v1`
- `一个api的密钥是`：Sub2API 的 API key

密钥不会写入仓库文件，也不要提交。运行时生成的 Codex 配置保存在：

```bash
.runtime/codex-sub2api/config.toml
```

`.runtime/` 已经在 `.gitignore` 中。

## 启动方式

```bash
cd /mnt/d/桌面/养虾一梯队/agentic-sdlc-platform
START_CHAINLIT=true bash scripts/start-with-sub2api-codex.sh
```

旧启动脚本 `scripts/start-with-proxy-codex.sh` 仍然可用；它现在默认也是 `CODEX_PROVIDER=sub2api`。

默认环境：

```bash
CODEX_PROVIDER=sub2api
CODEX_DRY_RUN=false
CODEX_MODE=exec
CODEX_MODEL=gpt-5.4-fast
CODEX_SERVICE_TIER=fast
CODEX_SANDBOX=workspace-write
CODEX_SESSION_MODE=resume
CODEX_SERVER_DOC=/mnt/d/桌面/服务器.md
```

## 单独生成配置

```bash
bash scripts/configure-codex-sub2api.sh
source .runtime/codex.env
```

然后可以做最小验证：

```bash
tmpdir=$(mktemp -d)
codex exec -C "$tmpdir" --json -m "$CODEX_MODEL" -s "$CODEX_SANDBOX" \
  --output-last-message "$tmpdir/out.md" \
  "只回复 OK，不要修改文件" \
  > "$tmpdir/events.jsonl" 2> "$tmpdir/stderr.log"
cat "$tmpdir/out.md"
```

如果输出 `OK`，说明 `codex exec` 已经走 Sub2API，而不是旧的 ChatGPT refresh token。

## 回退到 CLIProxyAPI

如果后续还要使用原来的本机 CLIProxyAPI：

```bash
CODEX_PROVIDER=cliproxyapi START_CHAINLIT=true bash scripts/start-with-proxy-codex.sh
```

这个模式仍会检查 `http://127.0.0.1:8417/management.html`。
