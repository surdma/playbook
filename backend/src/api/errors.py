"""Map domain exceptions to structured JSON HTTP error responses."""

from __future__ import annotations

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from src.domain.exceptions import AuraVibeError, BatchValidationError


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(BatchValidationError)
    async def handle_batch_validation(
        _request: Request, exc: BatchValidationError
    ) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "error": {
                    "code": exc.code,
                    "message": str(exc),
                    "fields": [{"path": e.path, "message": e.message} for e in exc.errors],
                }
            },
        )

    @app.exception_handler(AuraVibeError)
    async def handle_domain_error(_request: Request, exc: AuraVibeError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "error": {
                    "code": exc.code,
                    "message": str(exc),
                }
            },
        )
