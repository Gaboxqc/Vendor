"""The API under /api: what each endpoint needs, and the one shape every error has."""

import os
from collections.abc import Callable
from datetime import UTC, datetime, timedelta, timezone

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy import Engine
from starlette.exceptions import HTTPException

from app import db
from app.search import Readers

# Nicaragua has kept UTC-6 all year since 2006. A fixed offset needs no time zone data, which
# Python on Windows does not have without an extra package.
MANAGUA = timezone(timedelta(hours=-6), "America/Managua")


class ApiError(Exception):
    """An error the screen can turn into Spanish by its code."""

    def __init__(self, status: int, code: str, message: str) -> None:
        super().__init__(message)
        self.status = status
        self.code = code
        self.message = message


def error(status: int, code: str, message: str) -> JSONResponse:
    return JSONResponse({"code": code, "message": message}, status_code=status)


HTTP_CODES = {401: "unauthorized", 404: "not_found", 405: "method_not_allowed"}


def add_error_handlers(app: FastAPI) -> None:
    """Every error is `{"code": ..., "message": ...}`, as design.md says."""

    @app.exception_handler(ApiError)
    async def api_error(request: Request, exc: ApiError) -> JSONResponse:
        return error(exc.status, exc.code, exc.message)

    @app.exception_handler(RequestValidationError)
    async def invalid(request: Request, exc: RequestValidationError) -> JSONResponse:
        return error(422, "invalid_request", "The request is not valid.")

    @app.exception_handler(HTTPException)
    async def http_error(request: Request, exc: HTTPException) -> JSONResponse:
        return error(exc.status_code, HTTP_CODES.get(exc.status_code, "error"), str(exc.detail))


# What endpoints depend on. Tests swap them for the test database, saved pages and a fixed clock.
def get_engine() -> Engine:
    return db.engine()


def get_readers() -> Readers | None:
    """None means the real sites."""
    return None


def public_url() -> str | None:
    """Where sellers open Vendor when it is not this server's own address, such as
    `https://gabrielmayorga.dev/vendor` behind the personal site's rewrite (decision 020). Render
    sets it as PUBLIC_URL; on the PC and in tests it is unset."""
    return os.environ.get("PUBLIC_URL", "").rstrip("/") or None


def get_clock() -> Callable[[], datetime]:
    return lambda: datetime.now(UTC)
