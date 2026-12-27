# coroutines-app

Gradio UI client (`app.py`) and async `httpx` client (`client.py`) for testing coroutine-style `LoginRepository` health checks (`GET /health`) and login requests (`POST /login`) against a FastAPI backend, with strict password redaction in JSON responses.

Reference docs: [Kotlin coroutines on Android](https://developer.android.com/kotlin/coroutines) (see also local notes in `coroutines.md`).

This client expects a backend such as the companion FastAPI auth API (`GET /health`, `POST /login`) listening on `API_BASE_URL` (default `http://127.0.0.1:8000`).

## Install
```bash
python -m pip install -r requirements.txt
```

## Run
```bash
API_BASE_URL=http://127.0.0.1:8000 python app.py
```

## Test
```bash
python -m unittest discover -s . -p "test_*.py" -v
```
