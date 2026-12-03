"""Maps request errors to HTTP status codes (ADR 0005).

Every core error maps through `ERROR_STATUS`, except `ParseError`, which has its own
handler so it can make its message safe and log the cause.
"""

import logging

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from plumbline.connectors import ParseError
from plumbline.core.errors import (
    Conflict,
    InvalidInput,
    NotFound,
    Unavailable,
    Unsupported,
    safe_parse_message,
)

log = logging.getLogger(__name__)

# ParseError is not here: it has its own handler (logs, replaces unsafe text).
ERROR_STATUS: dict[type[Exception], int] = {
    InvalidInput: 422,
    Conflict: 409,
    Unsupported: 415,
    NotFound: 404,
    Unavailable: 503,
}


def register(app: FastAPI) -> None:
    for error, status in ERROR_STATUS.items():
        # status=status binds this pass's value; a bare closure would see the last one.
        def handle(request: Request, exc: Exception, status: int = status):
            return JSONResponse({"detail": str(exc)}, status_code=status)

        app.add_exception_handler(error, handle)

    def handle_parse_error(request: Request, exc: ParseError):
        log.warning("parse error: %s", exc, exc_info=exc)
        return JSONResponse({"detail": safe_parse_message(exc)}, status_code=422)

    app.add_exception_handler(ParseError, handle_parse_error)
