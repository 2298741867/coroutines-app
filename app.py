import gradio as gr

from client import check_api_health, make_login_request


def build_demo() -> gr.Blocks:
    with gr.Blocks(title="Coroutines LoginRepository UI") as demo:
        gr.Markdown("## Coroutines `LoginRepository.makeLoginRequest` Tester")
        with gr.Row():
            health_btn = gr.Button("Check GET /health")
            health_out = gr.JSON(label="FastAPI Health Status")
        health_btn.click(fn=check_api_health, outputs=health_out)

        with gr.Row():
            user_box = gr.Textbox(
                label="Username", placeholder="Enter username", value=""
            )
            pass_box = gr.Textbox(
                label="Password",
                type="password",
                placeholder="Enter password",
                value="",
            )
        login_btn = gr.Button("Send POST /login", variant="primary")
        login_out = gr.JSON(label="Coroutine Result")
        login_btn.click(
            fn=make_login_request,
            inputs=[user_box, pass_box],
            outputs=login_out,
        )
    return demo


demo = build_demo()

if __name__ == "__main__":
    demo.launch(server_name="127.0.0.1", server_port=7860)
