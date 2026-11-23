"""Root ASGI shim for `uv run fastapi dev` / `uv run fastapi run`."""

from src.main import app

__all__ = ["app"]
