from __future__ import annotations

from typing import Any

from rest_framework.exceptions import APIException, ValidationError
from rest_framework.response import Response
from rest_framework.views import exception_handler


def handle_exception(exc: Exception, context: dict[str, Any]) -> Response | None:
    response = exception_handler(exc, context)
    if response is None or not isinstance(exc, APIException):
        return response
    response.data = error_envelope(exc)
    return response


def error_envelope(exc: APIException) -> dict[str, Any]:
    if isinstance(exc, ValidationError):
        return {
            "error": {
                "code": "validation_error",
                "message": "The request is invalid.",
                "details": exc.detail,
            }
        }
    return {"error": {"code": exc.default_code, "message": str(exc.detail)}}
