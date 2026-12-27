import json
import os
from typing import Any

import httpx

DEFAULT_API_BASE_URL = "http://127.0.0.1:8000"
_REDACTED = "********"
_PASSWORD_KEYS = {"password", "passwd", "passphrase"}


def get_api_base_url() -> str:
    return os.getenv("API_BASE_URL", DEFAULT_API_BASE_URL).rstrip("/")


def _media_type(resp: httpx.Response) -> str:
    return resp.headers.get("content-type", "").split(";", 1)[0].strip().lower()


def _parse_response_body(resp: httpx.Response, *, wrap_text: bool) -> Any:
    if _media_type(resp) == "application/json":
        try:
            return resp.json()
        except (json.JSONDecodeError, ValueError):
            return {"raw": resp.text} if wrap_text else resp.text
    return {"raw": resp.text} if wrap_text else resp.text


def _redact_password(value: Any, password: str) -> Any:
    if isinstance(value, dict):
        redacted: dict[Any, Any] = {}
        for key, item in value.items():
            if str(key).lower() in _PASSWORD_KEYS:
                redacted[key] = _REDACTED
            else:
                redacted[key] = _redact_password(item, password)
        return redacted
    if isinstance(value, list):
        return [_redact_password(item, password) for item in value]
    if isinstance(value, str) and password and password in value:
        return value.replace(password, _REDACTED)
    return value


async def check_api_health(
    *,
    base_url: str | None = None,
    transport: httpx.AsyncBaseTransport | None = None,
) -> dict:
    url = (base_url or get_api_base_url()).rstrip("/")
    try:
        async with httpx.AsyncClient(timeout=5.0, transport=transport) as client:
            resp = await client.get(f"{url}/health")
            body = _parse_response_body(resp, wrap_text=False)
            return {
                "kotlin_result": "Result.Success"
                if resp.is_success
                else "Result.Error",
                "http_status": resp.status_code,
                "data": body,
            }
    except httpx.RequestError as exc:
        return {
            "kotlin_result": "Result.Error",
            "exception": type(exc).__name__,
            "message": f"Could not reach {url}: {exc}",
        }


async def make_login_request(
    username: str,
    password: str,
    *,
    base_url: str | None = None,
    transport: httpx.AsyncBaseTransport | None = None,
) -> dict:
    url = (base_url or get_api_base_url()).rstrip("/")
    payload = {"username": username, "password": password}
    safe_request = {"username": username, "password": _REDACTED}
    try:
        async with httpx.AsyncClient(timeout=5.0, transport=transport) as client:
            resp = await client.post(f"{url}/login", json=payload)
            body = _redact_password(
                _parse_response_body(resp, wrap_text=True), password
            )
            if resp.is_success:
                return {
                    "kotlin_result": "Result.Success(LoginResponse)",
                    "http_status": resp.status_code,
                    "request": safe_request,
                    "response": body,
                }
            return {
                "kotlin_result": "Result.Error(HttpException)",
                "http_status": resp.status_code,
                "request": safe_request,
                "error": body,
            }
    except httpx.RequestError as exc:
        return {
            "kotlin_result": "Result.Error(IOException)",
            "request": safe_request,
            "message": f"Could not reach {url}: {exc}",
        }
