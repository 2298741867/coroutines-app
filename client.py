import os

import httpx

DEFAULT_API_BASE_URL = "http://127.0.0.1:8000"


def get_api_base_url() -> str:
    return os.getenv("API_BASE_URL", DEFAULT_API_BASE_URL).rstrip("/")


async def check_api_health(
    *,
    base_url: str | None = None,
    transport: httpx.AsyncBaseTransport | None = None,
) -> dict:
    url = (base_url or get_api_base_url()).rstrip("/")
    try:
        async with httpx.AsyncClient(timeout=5.0, transport=transport) as client:
            resp = await client.get(f"{url}/health")
            body = (
                resp.json()
                if resp.headers.get("content-type", "").startswith("application/json")
                else resp.text
            )
            return {
                "kotlin_result": "Result.Success",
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
    safe_request = {"username": username, "password": "********"}
    try:
        async with httpx.AsyncClient(timeout=5.0, transport=transport) as client:
            resp = await client.post(f"{url}/login", json=payload)
            body = (
                resp.json()
                if resp.headers.get("content-type", "").startswith("application/json")
                else {"raw": resp.text}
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
