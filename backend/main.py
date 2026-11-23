"""Default ASGI entrypoint for `uv run fastapi dev` and `uv run fastapi run`."""

from src.api.app import create_app

app = create_app()
