import os
import httpx
import gradio as gr

API_BASE_URL = os.getenv("API_BASE_URL", "http://127.0.0.1:8000")

async def check_api_health():
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            resp = await client.get(f"{API_BASE_URL}/health")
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
            "message": f"Could not reach {API_BASE_URL}: {exc}",
        }

async def make_login_request(username: str, password: str):
    payload = {"username": username, "password": password}
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            resp = await client.post(f"{API_BASE_URL}/login", json=payload)
            body = (
                resp.json()
                if resp.headers.get("content-type", "").startswith("application/json")
                else {"raw": resp.text}
            )
            safe_request = {"username": payload["username"], "password": "********"}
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
            "request": {"username": payload["username"], "password": "********"},
            "message": f"Could not reach {API_BASE_URL}: {exc}",
        }

with gr.Blocks(title="Coroutines LoginRepository UI") as demo:
    gr.Markdown("## Coroutines `LoginRepository.makeLoginRequest` Tester")
    with gr.Row():
        health_btn = gr.Button("Check GET /health")
        health_out = gr.JSON(label="FastAPI Health Status")
    health_btn.click(fn=check_api_health, outputs=health_out)

    with gr.Row():
        user_box = gr.Textbox(label="Username", value="admin")
        pass_box = gr.Textbox(label="Password", type="password", value="password")
    login_btn = gr.Button("Send POST /login", variant="primary")
    login_out = gr.JSON(label="Coroutine Result")
    login_btn.click(
        fn=make_login_request,
        inputs=[user_box, pass_box],
        outputs=login_out,
    )

if __name__ == "__main__":
    demo.launch(server_name="127.0.0.1", server_port=7860)
