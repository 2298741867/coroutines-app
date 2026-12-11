# coroutines-app

Gradio UI client (`app.py`) for testing coroutine-style `LoginRepository` health checks (`GET /health`) and login requests (`POST /login`) against a FastAPI backend, with password redaction in JSON responses.

## Run
```bash
API_BASE_URL=http://127.0.0.1:8000 python app.py
```
