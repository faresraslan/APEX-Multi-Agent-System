"""Application exception types and FastAPI exception handlers.

All error responses share one envelope::

    {"error": {"code": "...", "message": "...", "details": ...}}

Unhandled exceptions are logged server-side and returned as a generic 500 so
that internal details (stack traces, connection strings, SQL) never leak.
Database errors are mapped to safe, generic responses:

* ``IntegrityError``                     -> 409 ``integrity_conflict``
* ``OperationalError`` / ``InterfaceError`` -> 503 ``database_unavailable``
* any other ``SQLAlchemyError``          -> 500 ``internal_error`` (generic handler)
"""

from __future__ import annotations

import logging
from typing import Any

from fastapi import FastAPI, Request, status
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError, InterfaceError, OperationalError
from starlette.exceptions import HTTPException as StarletteHTTPException

logger = logging.getLogger(__name__)


class APEXError(Exception):
    """Base class for expected, domain-level application errors.

    ``code`` defaults to the class attribute; a more specific machine-readable
    code (e.g. ``project_archived``) may be passed per instance.
    """

    status_code: int = status.HTTP_400_BAD_REQUEST
    code: str = "apex_error"

    def __init__(
        self, message: str, *, details: Any | None = None, code: str | None = None
    ) -> None:
        super().__init__(message)
        self.message = message
        self.details = details
        if code is not None:
            self.code = code


class NotFoundError(APEXError):
    status_code = status.HTTP_404_NOT_FOUND
    code = "not_found"


class ConflictError(APEXError):
    """The request is valid but conflicts with the current resource state."""

    status_code = status.HTTP_409_CONFLICT
    code = "conflict"


class ServiceUnavailableError(APEXError):
    status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    code = "service_unavailable"


def _error_body(code: str, message: str, details: Any | None = None) -> dict[str, Any]:
    return {"error": {"code": code, "message": message, "details": details}}


async def _apex_error_handler(_: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, APEXError)
    return JSONResponse(
        status_code=exc.status_code,
        content=jsonable_encoder(_error_body(exc.code, exc.message, exc.details)),
    )


async def _http_exception_handler(_: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, StarletteHTTPException)
    return JSONResponse(
        status_code=exc.status_code,
        content=_error_body("http_error", str(exc.detail)),
        headers=getattr(exc, "headers", None),
    )


async def _validation_exception_handler(_: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, RequestValidationError)
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        content=jsonable_encoder(
            _error_body("validation_error", "Request validation failed.", exc.errors())
        ),
    )


async def _integrity_error_handler(request: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, IntegrityError)
    constraint = getattr(getattr(exc.orig, "diag", None), "constraint_name", None)
    logger.warning(
        "Integrity error on %s %s (constraint=%s, error=%s)",
        request.method,
        request.url.path,
        constraint,
        type(exc.orig).__name__,
    )
    return JSONResponse(
        status_code=status.HTTP_409_CONFLICT,
        content=_error_body(
            "integrity_conflict",
            "The request conflicts with the current state of stored data.",
        ),
    )


async def _database_unavailable_handler(request: Request, exc: Exception) -> JSONResponse:
    logger.error(
        "Database unavailable on %s %s (%s)",
        request.method,
        request.url.path,
        type(exc).__name__,
    )
    return JSONResponse(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        content=_error_body("database_unavailable", "The database is currently unavailable."),
    )


async def _unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    logger.exception("Unhandled error on %s %s", request.method, request.url.path, exc_info=exc)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content=_error_body("internal_error", "An unexpected error occurred."),
    )


def register_exception_handlers(app: FastAPI) -> None:
    """Attach all APEX exception handlers to the application."""
    app.add_exception_handler(APEXError, _apex_error_handler)
    app.add_exception_handler(StarletteHTTPException, _http_exception_handler)
    app.add_exception_handler(RequestValidationError, _validation_exception_handler)
    app.add_exception_handler(IntegrityError, _integrity_error_handler)
    app.add_exception_handler(OperationalError, _database_unavailable_handler)
    app.add_exception_handler(InterfaceError, _database_unavailable_handler)
    app.add_exception_handler(Exception, _unhandled_exception_handler)
