"""The one table mapping request errors to HTTP status codes (ADR 0005)."""

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from plumbline.connectors import ParseError
from plumbline.core.errors import (
    Conflict,
    InvalidInput,
    NotFound,
    Unavailable,
    Unsupported,
)

ERROR_STATUS: dict[type[Exception], int] = {
    InvalidInput: 422,
    Conflict: 409,
    Unsupported: 415,
    NotFound: 404,
    Unavailable: 503,
    ParseError: 422,
}


def register(app: FastAPI) -> None:
    for error, status in ERROR_STATUS.items():
        # status=status binds this pass's value; a bare closure would see the last one.
        def handle(request: Request, exc: Exception, status: int = status):
            return JSONResponse({"detail": str(exc)}, status_code=status)

        app.add_exception_handler(error, handle)
