"""The search engine's API under /api: what each endpoint needs, and the one shape every error
has."""

from datetime import timedelta, timezone

import httpx
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

from app.search import Readers, api_client

# Nicaragua has kept UTC-6 all year since 2006. A fixed offset needs no time zone data, which
# Python on Windows does not have without an extra package.
MANAGUA = timezone(timedelta(hours=-6), "America/Managua")


class ApiError(Exception):
    """An error with a code, like the ones the Gabox API gives the screens."""

    def __init__(self, status: int, code: str, message: str) -> None:
        super().__init__(message)
        self.status = status
        self.code = code
        self.message = message


def error(status: int, code: str, message: str) -> JSONResponse:
    return JSONResponse({"code": code, "message": message}, status_code=status)


HTTP_CODES = {401: "unauthorized", 404: "not_found", 405: "method_not_allowed"}


def add_error_handlers(app: FastAPI) -> None:
    """Every error is `{"code": ..., "message": ...}`."""

    @app.exception_handler(ApiError)
    async def api_error(request: Request, exc: ApiError) -> JSONResponse:
        return error(exc.status, exc.code, exc.message)

    @app.exception_handler(RequestValidationError)
    async def invalid(request: Request, exc: RequestValidationError) -> JSONResponse:
        return error(422, "invalid_request", "The request is not valid.")

    @app.exception_handler(HTTPException)
    async def http_error(request: Request, exc: HTTPException) -> JSONResponse:
        return error(exc.status_code, HTTP_CODES.get(exc.status_code, "error"), str(exc.detail))


# What endpoints depend on. Tests swap them for a fake Gabox API and saved pages.
def get_api() -> httpx.Client:
    return api_client()


def get_readers() -> Readers | None:
    """None means the real sites."""
    return None
