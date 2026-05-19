from __future__ import annotations

from hmac import compare_digest

from fastapi import Header, HTTPException, status

from app.core.config import get_settings


def _extract_bearer_token(authorization: str | None) -> str | None:
    if authorization is None:
        return None
    scheme, _, token = authorization.partition(" ")
    if scheme.lower() != "bearer" or not token.strip():
        return None
    return token.strip()


def require_api_access(
    authorization: str | None = Header(default=None),
    x_api_key: str | None = Header(default=None, alias="X-API-Key"),
) -> None:
    expected_token = get_settings().api_bearer_token.strip()
    if not expected_token:
        return
    bearer_token = _extract_bearer_token(authorization)
    if bearer_token and compare_digest(bearer_token, expected_token):
        return
    if x_api_key and compare_digest(x_api_key.strip(), expected_token):
        return
    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="missing or invalid api token",
        headers={"WWW-Authenticate": "Bearer"},
    )
