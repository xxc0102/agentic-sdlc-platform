from __future__ import annotations

import httpx


async def send_feishu_notification(webhook_url: str, event: str, text: str) -> bool:
    if not webhook_url:
        return False
    payload = {"msg_type": "text", "content": {"text": f"[{event}] {text}"}}
    async with httpx.AsyncClient(timeout=10) as client:
        response = await client.post(webhook_url, json=payload)
    return response.status_code < 400

