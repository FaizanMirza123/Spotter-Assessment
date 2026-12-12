from __future__ import annotations

import logging
from typing import Any

import httpx
import pytest
import respx
from rest_framework.test import APIClient
from rest_framework.throttling import ScopedRateThrottle

from integrations.here_geocoding import AUTOSUGGEST_URL
from tests.fixture_files import load_fixture, recorded_response

URL = "/api/geocode/suggest"
RECORD = load_fixture("here/autosuggest_denver.json")


def _error(response: Any) -> dict[str, Any]:
    return response.json()["error"]


def test_suggest_requires_three_characters(api_client: APIClient) -> None:
    response = api_client.get(URL, {"q": "De"})

    assert response.status_code == 400
    assert _error(response)["code"] == "validation_error"
    assert "q" in _error(response)["details"]


def test_suggest_returns_contract_shape(api_client: APIClient, http_mock: respx.MockRouter) -> None:
    http_mock.get(AUTOSUGGEST_URL).mock(return_value=recorded_response(RECORD))

    response = api_client.get(URL, {"q": "Denver"})

    suggestions = response.json()["suggestions"]
    assert response.status_code == 200
    assert len(suggestions) == sum("position" in item for item in RECORD["body"]["items"])
    assert all(set(suggestion) == {"id", "label", "lat", "lng"} for suggestion in suggestions)


def test_suggest_is_cached_case_insensitively(
    api_client: APIClient, http_mock: respx.MockRouter
) -> None:
    route = http_mock.get(AUTOSUGGEST_URL).mock(return_value=recorded_response(RECORD))

    first = api_client.get(URL, {"q": "Denver"})
    second = api_client.get(URL, {"q": "  DENVER "})

    assert route.call_count == 1
    assert second.json() == first.json()


def test_upstream_rate_limit_maps_to_503(
    api_client: APIClient, http_mock: respx.MockRouter
) -> None:
    http_mock.get(AUTOSUGGEST_URL).mock(return_value=httpx.Response(429))

    response = api_client.get(URL, {"q": "Denver"})

    assert response.status_code == 503
    assert _error(response)["code"] == "upstream_rate_limited"


def test_suggest_throttle_returns_429_envelope(
    api_client: APIClient, http_mock: respx.MockRouter, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(ScopedRateThrottle, "THROTTLE_RATES", {"suggest": "2/min"})
    http_mock.get(AUTOSUGGEST_URL).mock(return_value=recorded_response(RECORD))

    statuses = [api_client.get(URL, {"q": "Denver"}).status_code for _ in range(3)]
    throttled = api_client.get(URL, {"q": "Denver"})

    assert statuses == [200, 200, 429]
    assert _error(throttled)["code"] == "throttled"


def test_upstream_error_never_leaks_api_key(
    api_client: APIClient,
    http_mock: respx.MockRouter,
    caplog: pytest.LogCaptureFixture,
) -> None:
    http_mock.get(AUTOSUGGEST_URL).mock(return_value=httpx.Response(500))
    caplog.set_level(logging.DEBUG)

    response = api_client.get(URL, {"q": "Denver"})

    assert response.status_code == 502
    assert _error(response)["code"] == "upstream_unavailable"
    assert "test-here-key" not in response.content.decode()
    assert "test-here-key" not in caplog.text
    assert "apiKey=***" in caplog.text


def test_unexpected_error_returns_generic_envelope(
    api_client: APIClient, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    def explode(*_: object) -> None:
        raise RuntimeError("internal detail")

    monkeypatch.setattr("api.views.geocoding.suggest_places", explode)
    caplog.set_level(logging.CRITICAL)

    response = api_client.get(URL, {"q": "Denver"})

    assert response.status_code == 500
    assert _error(response)["code"] == "internal_error"
    assert "internal detail" not in response.content.decode()
