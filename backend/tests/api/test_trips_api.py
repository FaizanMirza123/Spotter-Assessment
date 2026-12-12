from __future__ import annotations

import copy
from datetime import datetime, timedelta
from typing import Any

import httpx
import pytest
import respx
from rest_framework.test import APIClient
from rest_framework.throttling import ScopedRateThrottle

from api.serializers.trips import TripPlanRequestSerializer
from integrations.here_routing import ROUTES_URL
from integrations.open_meteo import FORECAST_URL
from tests.fixture_files import load_fixture, recorded_response
from tests.recorded import serve_here, serve_open_meteo

URL = "/api/trips/plan"
TRIP_WEATHER = load_fixture("open_meteo/trip_denver_chicago.json")
NO_MATCH = load_fixture("here/routes_no_match.json")

TOP_LEVEL_KEYS = {
    "departure_time",
    "load_weight_lb",
    "checkpoint_interval_mi",
    "recommended_route_id",
    "recommendation_reason",
    "notices",
    "routes",
    "corridor",
}
ROUTE_KEYS = {
    "id",
    "label",
    "source",
    "rank",
    "distance_mi",
    "duration_s",
    "arrival_time",
    "geometry",
    "risk_segments",
    "position_samples",
    "summary",
    "checkpoints",
}
SUMMARY_KEYS = {
    "no_travel_mi",
    "severe_mi",
    "high_mi",
    "moderate_mi",
    "low_mi",
    "unknown_mi",
    "average_risk",
    "max_level",
}
CHECKPOINT_KEYS = {
    "index",
    "distance_mi",
    "owned_start_mi",
    "owned_end_mi",
    "lat",
    "lng",
    "eta",
    "forecast_time",
    "weather",
    "levels",
    "wind_metric",
    "load_rule_applied",
    "risk_level",
    "drivers",
    "unknown_reason",
}


def _iso(moment: datetime) -> str:
    return moment.strftime("%Y-%m-%dT%H:%M:%SZ")


def _payload(departure: datetime) -> dict[str, Any]:
    return {
        "origin": {"label": "Denver, CO, United States", "lat": 39.7392, "lng": -104.9903},
        "destination": {"label": "Chicago, IL, United States", "lat": 41.8781, "lng": -87.6298},
        "departure_time": _iso(departure),
        "load_weight_lb": 42_000,
        "checkpoint_interval_mi": 25,
    }


@pytest.fixture(autouse=True)
def frozen_now(monkeypatch: pytest.MonkeyPatch, recorded_now_utc: datetime) -> None:
    monkeypatch.setattr("api.views.trips.timezone.now", lambda: recorded_now_utc)


def _has_at_most_decimals(value: float, decimals: int) -> bool:
    return round(value, decimals) == value


def test_plan_matches_contract(
    api_client: APIClient, http_mock: respx.MockRouter, recorded_departure_utc: datetime
) -> None:
    serve_here(http_mock)
    serve_open_meteo(http_mock, TRIP_WEATHER)

    response = api_client.post(URL, _payload(recorded_departure_utc), format="json")

    assert response.status_code == 200
    body = response.json()
    assert set(body) == TOP_LEVEL_KEYS
    assert body["departure_time"] == _iso(recorded_departure_utc)
    assert len(body["routes"]) == 3
    for route in body["routes"]:
        assert set(route) == ROUTE_KEYS
        assert set(route["summary"]) == SUMMARY_KEYS
        assert all(set(checkpoint) == CHECKPOINT_KEYS for checkpoint in route["checkpoints"])
        assert _has_at_most_decimals(route["distance_mi"], 1)
        assert all(
            _has_at_most_decimals(checkpoint["distance_mi"], 1)
            for checkpoint in route["checkpoints"]
        )
        first_lng, first_lat = route["geometry"]["coordinates"][0]
        assert (round(first_lng), round(first_lat)) == (-105, 40)
        assert all(
            _has_at_most_decimals(value, 5)
            for point in route["geometry"]["coordinates"]
            for value in point
        )


def _without_origin(payload: dict[str, Any]) -> None:
    del payload["origin"]


def _set(path: tuple[str, ...], value: Any):
    def mutate(payload: dict[str, Any]) -> None:
        target = payload
        for key in path[:-1]:
            target = target[key]
        target[path[-1]] = value

    return mutate


def _same_destination(payload: dict[str, Any]) -> None:
    payload["destination"] = copy.deepcopy(payload["origin"])


@pytest.mark.parametrize(
    ("mutate", "error_path"),
    [
        (_without_origin, ("origin",)),
        (_set(("origin", "lat"), 91), ("origin", "lat")),
        (_set(("destination", "lng"), -181), ("destination", "lng")),
        (_set(("load_weight_lb",), -1), ("load_weight_lb",)),
        (_set(("load_weight_lb",), 80_001), ("load_weight_lb",)),
        (_set(("checkpoint_interval_mi",), 30), ("checkpoint_interval_mi",)),
        (_set(("departure_time",), "2026-12-13T15:00:00"), ("departure_time",)),
        (_same_destination, ("non_field_errors",)),
    ],
    ids=[
        "missing-origin",
        "lat-91",
        "lng-minus-181",
        "load-negative",
        "load-80001",
        "interval-30",
        "naive-departure",
        "same-place",
    ],
)
def test_plan_rejects_invalid_input(
    api_client: APIClient,
    recorded_departure_utc: datetime,
    mutate: Any,
    error_path: tuple[str, ...],
) -> None:
    payload = _payload(recorded_departure_utc)
    mutate(payload)

    response = api_client.post(URL, payload, format="json")

    assert response.status_code == 400
    error = response.json()["error"]
    assert error["code"] == "validation_error"
    details = error["details"]
    for key in error_path:
        details = details[key]
    assert details


@pytest.mark.parametrize(
    ("offset", "accepted"),
    [
        (-timedelta(minutes=16), False),
        (-timedelta(minutes=15), True),
        (timedelta(days=7), True),
        (timedelta(days=7, minutes=1), False),
    ],
    ids=["16-min-ago", "15-min-ago", "in-7-days", "in-7-days-1-min"],
)
def test_departure_window_boundaries(
    recorded_now_utc: datetime, offset: timedelta, accepted: bool
) -> None:
    payload = _payload(recorded_now_utc.replace(microsecond=0) + offset)
    now = recorded_now_utc.replace(microsecond=0)

    serializer = TripPlanRequestSerializer(data=payload, context={"now_utc": now})

    assert serializer.is_valid() is accepted
    assert accepted or "departure_time" in serializer.errors


@pytest.mark.parametrize("load_weight_lb", [0, 80_000])
def test_plan_request_serializer_accepts_load_boundaries(
    recorded_departure_utc: datetime, recorded_now_utc: datetime, load_weight_lb: int
) -> None:
    payload = _payload(recorded_departure_utc) | {"load_weight_lb": load_weight_lb}

    serializer = TripPlanRequestSerializer(data=payload, context={"now_utc": recorded_now_utc})

    assert serializer.is_valid(), serializer.errors


def test_no_route_maps_to_422(
    api_client: APIClient, http_mock: respx.MockRouter, recorded_departure_utc: datetime
) -> None:
    http_mock.get(ROUTES_URL).mock(return_value=recorded_response(NO_MATCH))

    response = api_client.post(URL, _payload(recorded_departure_utc), format="json")

    assert response.status_code == 422
    assert response.json()["error"] == {
        "code": "route_not_found",
        "message": NO_MATCH["body"]["notices"][0]["title"],
    }


def test_here_rate_limit_maps_to_503(
    api_client: APIClient, http_mock: respx.MockRouter, recorded_departure_utc: datetime
) -> None:
    http_mock.get(ROUTES_URL).mock(return_value=httpx.Response(429))

    response = api_client.post(URL, _payload(recorded_departure_utc), format="json")

    assert response.status_code == 503
    assert response.json()["error"]["code"] == "upstream_rate_limited"


def test_weather_outage_maps_to_502(
    api_client: APIClient, http_mock: respx.MockRouter, recorded_departure_utc: datetime
) -> None:
    serve_here(http_mock)
    weather = http_mock.get(FORECAST_URL).mock(return_value=httpx.Response(500))

    response = api_client.post(URL, _payload(recorded_departure_utc), format="json")

    assert response.status_code == 502
    assert response.json()["error"]["code"] == "upstream_unavailable"
    assert weather.call_count >= 2


def test_plan_throttle_returns_429(
    api_client: APIClient, monkeypatch: pytest.MonkeyPatch, recorded_departure_utc: datetime
) -> None:
    monkeypatch.setattr(ScopedRateThrottle, "THROTTLE_RATES", {"plan": "1/hour"})
    invalid = _payload(recorded_departure_utc) | {"load_weight_lb": -1}

    first = api_client.post(URL, invalid, format="json")
    second = api_client.post(URL, invalid, format="json")

    assert first.status_code == 400
    assert second.status_code == 429
    assert second.json()["error"]["code"] == "throttled"
