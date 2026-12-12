from __future__ import annotations

import copy
from collections.abc import Iterator
from datetime import datetime
from typing import Any

import httpx
import pytest
import respx

from domain.geo import Coordinate
from integrations.errors import RouteNotFound
from integrations.here_routing import (
    ROUTES_URL,
    fetch_detour_route,
    fetch_truck_routes,
    parse_routes,
)
from integrations.http import create_client
from tests.fixture_files import load_fixture, recorded_response

API_KEY = "test-here-key"
ORIGIN = Coordinate(lat=39.7392, lng=-104.9903)
DESTINATION = Coordinate(lat=41.8781, lng=-87.6298)
MAIN = load_fixture("here/routes_denver_chicago.json")
DETOURS = load_fixture("here/detours_denver_chicago.json")
NO_MATCH = load_fixture("here/routes_no_match.json")
RECORDED_ROUTE_BODIES = [MAIN["body"], *(detour["record"]["body"] for detour in DETOURS)]


@pytest.fixture
def client() -> Iterator[httpx.Client]:
    with create_client() as http_client:
        yield http_client


def _sections_total(route: dict[str, Any], field: str) -> float:
    return sum(section["summary"][field] for section in route["sections"])


def test_truck_request_sends_documented_params(
    http_mock: respx.MockRouter, client: httpx.Client, recorded_departure_utc: datetime
) -> None:
    route = http_mock.get(ROUTES_URL).mock(return_value=recorded_response(MAIN))

    fetch_truck_routes(ORIGIN, DESTINATION, recorded_departure_utc, 42_000, client, API_KEY)

    params = dict(route.calls.last.request.url.params)
    assert params == {
        "transportMode": "truck",
        "origin": "39.7392,-104.9903",
        "destination": "41.8781,-87.6298",
        "departureTime": recorded_departure_utc.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "alternatives": "3",
        "return": "polyline,summary,routeLabels",
        "spans": "length,duration,maxSpeed",
        "vehicle[grossWeight]": "34927",
        "vehicle[currentWeight]": "34927",
        "lang": "en-US",
        "apiKey": API_KEY,
    }
    assert params["departureTime"].endswith("Z")


def test_detour_request_uses_pass_through_via(
    http_mock: respx.MockRouter, client: httpx.Client, recorded_departure_utc: datetime
) -> None:
    route = http_mock.get(ROUTES_URL).mock(return_value=recorded_response(DETOURS[0]["record"]))
    via = Coordinate(lat=40.5, lng=-95.25)

    fetch_detour_route(ORIGIN, DESTINATION, via, recorded_departure_utc, 42_000, client, API_KEY)

    params = route.calls.last.request.url.params
    assert params["via"] == "40.5,-95.25!passThrough=true"
    assert params["alternatives"] == "0"


def test_detour_without_route_returns_none(
    http_mock: respx.MockRouter, client: httpx.Client, recorded_departure_utc: datetime
) -> None:
    http_mock.get(ROUTES_URL).mock(return_value=recorded_response(NO_MATCH))
    via = Coordinate(lat=40.5, lng=-95.25)

    detour = fetch_detour_route(
        ORIGIN, DESTINATION, via, recorded_departure_utc, 42_000, client, API_KEY
    )

    assert detour is None


@pytest.mark.parametrize("body", RECORDED_ROUTE_BODIES)
def test_recorded_routes_time_matches_here_summary(body: dict[str, Any]) -> None:
    parsed = parse_routes(body, source="here")

    for route, raw in zip(parsed, body["routes"], strict=True):
        assert route.candidate.timeline.duration_s == pytest.approx(
            _sections_total(raw, "duration"), abs=1
        )


@pytest.mark.parametrize("body", RECORDED_ROUTE_BODIES)
def test_recorded_routes_length_matches_here_summary(body: dict[str, Any]) -> None:
    parsed = parse_routes(body, source="here")

    for route, raw in zip(parsed, body["routes"], strict=True):
        assert route.candidate.timeline.length_m == pytest.approx(
            _sections_total(raw, "length"), rel=0.005
        )


def test_parse_extracts_route_labels() -> None:
    parsed = parse_routes(MAIN["body"], source="here")

    for route, raw in zip(parsed, MAIN["body"]["routes"], strict=True):
        expected = tuple(label["name"]["value"] for label in raw["routeLabels"])[:2]
        assert route.candidate.labels == expected
        assert len(route.candidate.labels) <= 2


def test_parse_flags_injected_critical_notice() -> None:
    body = copy.deepcopy(MAIN["body"])
    body["routes"][1]["sections"][0].setdefault("notices", []).append(
        {"code": "violatedVehicleRestriction", "severity": "critical", "title": "Restricted"}
    )

    parsed = parse_routes(body, source="here")

    assert [route.has_critical_notice for route in parsed] == [
        index == 1 for index in range(len(parsed))
    ]


def test_no_match_raises_route_not_found_with_notice_title(
    http_mock: respx.MockRouter, client: httpx.Client, recorded_departure_utc: datetime
) -> None:
    http_mock.get(ROUTES_URL).mock(return_value=recorded_response(NO_MATCH))
    pacific = Coordinate(lat=30.0, lng=-140.0)

    with pytest.raises(RouteNotFound) as raised:
        fetch_truck_routes(pacific, DESTINATION, recorded_departure_utc, 42_000, client, API_KEY)

    assert str(raised.value) == NO_MATCH["body"]["notices"][0]["title"]


def test_naive_departure_is_rejected(client: httpx.Client) -> None:
    with pytest.raises(ValueError):
        fetch_truck_routes(ORIGIN, DESTINATION, datetime(2026, 12, 13, 15), 42_000, client, API_KEY)
