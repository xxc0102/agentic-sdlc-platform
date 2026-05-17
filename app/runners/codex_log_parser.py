from __future__ import annotations

from pathlib import Path, PurePosixPath
from typing import Any


TimelineItem = dict[str, str]


def extract_thread_id(jsonl_events: list[dict[str, Any]]) -> str | None:
    for event in jsonl_events:
        if event.get("type") == "thread.started" and event.get("thread_id"):
            return str(event["thread_id"])
        if event.get("type") == "session_meta":
            payload = event.get("payload")
            if isinstance(payload, dict) and payload.get("id"):
                return str(payload["id"])
    return None


def extract_changed_files(jsonl_events: list[dict[str, Any]], cwd: Path | None = None) -> list[str]:
    changed_files: list[str] = []
    cwd_path = cwd.resolve() if cwd else None
    for event in jsonl_events:
        item = event.get("item")
        if not isinstance(item, dict) or item.get("type") != "file_change":
            continue
        changes = item.get("changes")
        if not isinstance(changes, list):
            continue
        for change in changes:
            if not isinstance(change, dict) or not change.get("path"):
                continue
            path = str(change["path"])
            if cwd_path is not None:
                candidate = Path(path)
                if candidate.is_absolute():
                    try:
                        path = str(candidate.resolve().relative_to(cwd_path))
                    except ValueError:
                        continue
            if path not in changed_files:
                changed_files.append(path)
    return changed_files


def _short_path(path: str) -> str:
    if not path:
        return "-"
    parts = PurePosixPath(path).parts
    if "backend" in parts:
        return str(PurePosixPath(*parts[parts.index("backend") :]))
    if "frontend" in parts:
        return str(PurePosixPath(*parts[parts.index("frontend") :]))
    return PurePosixPath(path).name or path


def _append_item(items: list[TimelineItem], kind: str, title: str, body: str, meta: str = "") -> None:
    if not body.strip():
        return
    items.append({"kind": kind, "title": title, "body": body, "meta": meta})


def _format_command_item(item: dict[str, Any]) -> TimelineItem | None:
    command = str(item.get("command") or "").strip()
    output = str(item.get("aggregated_output") or "").strip()
    if not command and not output:
        return None
    body = command if not output else f"{command}\n\n{output}"
    meta_parts = []
    if "exit_code" in item:
        meta_parts.append(f"exit_code={item.get('exit_code')}")
    if item.get("status"):
        meta_parts.append(str(item["status"]))
    return {
        "kind": "command",
        "title": "执行命令",
        "body": body,
        "meta": " · ".join(meta_parts),
    }


def _format_file_change_item(item: dict[str, Any]) -> TimelineItem | None:
    changes = item.get("changes")
    if not isinstance(changes, list):
        return None
    rows = []
    for change in changes:
        if not isinstance(change, dict):
            continue
        kind = str(change.get("kind") or "change")
        path = _short_path(str(change.get("path") or ""))
        rows.append(f"- {kind} {path}")
    if not rows:
        return None
    return {
        "kind": "file_change",
        "title": "文件变更",
        "body": "\n".join(rows),
        "meta": str(item.get("status") or ""),
    }


def build_codex_timeline(
    jsonl_events: list[dict[str, Any]],
    output: str,
    stderr: str,
) -> list[TimelineItem]:
    items: list[TimelineItem] = []
    for event in jsonl_events:
        item = event.get("item")
        if not isinstance(item, dict):
            continue
        item_type = item.get("type")
        if item_type == "agent_message":
            _append_item(
                items,
                "agent_message",
                "Codex",
                str(item.get("text") or ""),
            )
        elif item_type == "command_execution":
            command_item = _format_command_item(item)
            if command_item is not None:
                items.append(command_item)
        elif item_type == "file_change":
            file_change_item = _format_file_change_item(item)
            if file_change_item is not None:
                items.append(file_change_item)

    _append_item(items, "stderr", "STDERR", stderr)
    _append_item(items, "final_answer", "最终回答", output)
    return items
