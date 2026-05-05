"""Единая команда запуска: поднимает FastAPI на 127.0.0.1:8000 и открывает браузер.

Использование:
    uv run python scripts/run.py
    uv run python scripts/run.py --no-browser   # не открывать вкладку
    uv run python scripts/run.py --port 8080
"""
from __future__ import annotations

import sys
import threading
import webbrowser
from pathlib import Path

import typer

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import uvicorn  # noqa: E402

app = typer.Typer(add_completion=False, help=__doc__)


@app.command()
def main(
    host: str = "127.0.0.1",
    port: int = 8000,
    no_browser: bool = typer.Option(False, "--no-browser"),
) -> None:
    url = f"http://{host}:{port}/"
    if not no_browser:
        threading.Timer(1.5, lambda: webbrowser.open(url)).start()
    typer.echo(f"==> ethno-carty: {url}")
    from server.app import app as fastapi_app
    uvicorn.run(fastapi_app, host=host, port=port, reload=False, log_level="info")


if __name__ == "__main__":
    app()
