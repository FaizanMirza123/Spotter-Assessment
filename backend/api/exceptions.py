from __future__ import annotations

import logging
from typing import Any

from rest_framework import status
from rest_framework.exceptions import APIException, Throttled, ValidationError
from rest_framework.response import Response
from rest_framework.views import exception_handler

from integrations.errors import RouteNotFound, UpstreamError, UpstreamRateLimited

logger = logging.getLogger(__name__)

VALIDATION_MESSAGE = "Some fields are invalid."
RATE_LIMITED_MESSAGE = "The route or weather provider is busy. Please retry in a minute."
UNAVAILABLE_MESSAGE = "The route or weather provider is unavailable right now. Please try again."
INTERNAL_MESSAGE = "Something went wrong on our side. Please try again."


def _envelope(code: str, message: str, details: Any = None) -> dict[str, Any]:
    error: dict[str, Any] = {"code": code, "message": message}
    if details is not None:
        error["details"] = details
    return {"error": error}


def _upstream_response(exc: UpstreamError) -> Response:
    logger.warning("upstream failure: %s", exc)
    if isinstance(exc, UpstreamRateLimited):
        return Response(
            _envelope("upstream_rate_limited", RATE_LIMITED_MESSAGE),
            status=status.HTTP_503_SERVICE_UNAVAILABLE,
        )
    return Response(
        _envelope("upstream_unavailable", UNAVAILABLE_MESSAGE), status=status.HTTP_502_BAD_GATEWAY
    )


def _api_exception_envelope(exc: APIException) -> dict[str, Any]:
    if isinstance(exc, ValidationError):
        return _envelope("validation_error", VALIDATION_MESSAGE, exc.detail)
    if isinstance(exc, Throttled):
        return _envelope("throttled", str(exc.detail))
    return _envelope(str(exc.default_code), str(exc.detail))


def handle_exception(exc: Exception, context: dict[str, Any]) -> Response:
    if isinstance(exc, RouteNotFound):
        return Response(
            _envelope("route_not_found", str(exc)), status=status.HTTP_422_UNPROCESSABLE_ENTITY
        )
    if isinstance(exc, UpstreamError):
        return _upstream_response(exc)
    response = exception_handler(exc, context)
    if response is None:
        logger.error("unhandled API error", exc_info=exc)
        return Response(
            _envelope("internal_error", INTERNAL_MESSAGE),
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )
    if isinstance(exc, APIException):
        response.data = _api_exception_envelope(exc)
    return response
