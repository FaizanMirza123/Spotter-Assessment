from __future__ import annotations

from rest_framework.test import APIClient

ALLOWED_ORIGIN = "http://localhost:5173"


def test_health_returns_ok(api_client: APIClient) -> None:
    response = api_client.get("/api/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_cors_preflight_allows_configured_origin(api_client: APIClient) -> None:
    response = api_client.options(
        "/api/trips/plan",
        HTTP_ORIGIN=ALLOWED_ORIGIN,
        HTTP_ACCESS_CONTROL_REQUEST_METHOD="POST",
    )

    assert response.headers.get("access-control-allow-origin") == ALLOWED_ORIGIN


def test_cors_preflight_ignores_unknown_origin(api_client: APIClient) -> None:
    response = api_client.options(
        "/api/trips/plan",
        HTTP_ORIGIN="https://evil.example",
        HTTP_ACCESS_CONTROL_REQUEST_METHOD="POST",
    )

    assert "access-control-allow-origin" not in response.headers
