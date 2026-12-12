from __future__ import annotations

import copy
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from itertools import pairwise
from typing import Any

import httpx
import pytest
import respx
from django.core.cache import cache

from domain.geo import Coordinate
from integrations.http import create_client
from integrations.open_meteo import FORECAST_URL, fetch_series, snap
from tests.fixture_files import load_fixture, recorded_response

NOW = datetime(2026, 12, 12, 19, 5, tzinfo=UTC)
DENVER = Coordinate(lat=39.7, lng=-105.0)
CHICAGO = Coordinate(lat=41.9, lng=-87.6)


def _only_record(relative_path: str) -> dict[str, Any]:
    (record,) = load_fixture(relative_path).values()
    return record


TWO_LOCATIONS = _only_record("open_meteo/forecast_two_locations.json")
SINGLE_LOCATION_BODY = _only_record("open_meteo/forecast_single_location.json")["body"]


@pytest.fixture
def client() -> Iterator[httpx.Client]:
    with create_client() as http_client:
        yield http_client


def _repeat_single_location(request: httpx.Request) -> httpx.Response:
    count = len(request.url.params["latitude"].split(","))
    body = SINGLE_LOCATION_BODY if count == 1 else [SINGLE_LOCATION_BODY] * count
    return httpx.Response(200, json=body)


def test_snap_rounds_half_up_to_tenth_degree() -> None:
    assert snap(Coordinate(39.7392, -104.9903)) == Coordinate(39.7, -105.0)
    assert snap(Coordinate(39.75, -104.25)) == Coordinate(39.8, -104.2)


def test_fetch_sends_documented_params(http_mock: respx.MockRouter, client: httpx.Client) -> None:
    route = http_mock.get(FORECAST_URL).mock(return_value=recorded_response(TWO_LOCATIONS))

    fetch_series(
        [Coordinate(39.7392, -104.9903), Coordinate(41.8781, -87.6298)], NOW, client, cache
    )

    assert dict(route.calls.last.request.url.params) == {
        "latitude": "39.7,41.9",
        "longitude": "-105.0,-87.6",
        "hourly": "wind_speed_10m,wind_gusts_10m,rain,showers,snowfall",
        "wind_speed_unit": "mph",
        "precipitation_unit": "inch",
        "timezone": "GMT",
        "timeformat": "unixtime",
        "forecast_hours": "240",
    }


def test_fetch_parses_recorded_two_locations(
    http_mock: respx.MockRouter, client: httpx.Client
) -> None:
    http_mock.get(FORECAST_URL).mock(return_value=recorded_response(TWO_LOCATIONS))

    series = fetch_series([DENVER, CHICAGO], NOW, client, cache)

    assert set(series) == {DENVER, CHICAGO}
    for coordinate, raw in zip((DENVER, CHICAGO), TWO_LOCATIONS["body"], strict=True):
        location = series[coordinate]
        hourly = raw["hourly"]
        assert all(b - a == 3600 for a, b in pairwise(location.times_unix))
        assert location.gust_mph == tuple(hourly["wind_gusts_10m"])
        assert location.rain_in_hr == pytest.approx(
            [r + s for r, s in zip(hourly["rain"], hourly["showers"], strict=True)], abs=1e-9
        )


def test_fetch_normalises_single_location_object(
    http_mock: respx.MockRouter, client: httpx.Client
) -> None:
    http_mock.get(FORECAST_URL).mock(return_value=httpx.Response(200, json=SINGLE_LOCATION_BODY))

    series = fetch_series([DENVER], NOW, client, cache)

    assert series[DENVER].times_unix == tuple(SINGLE_LOCATION_BODY["hourly"]["time"])


def test_rain_is_null_when_a_component_is_null(
    http_mock: respx.MockRouter, client: httpx.Client
) -> None:
    record = copy.deepcopy(TWO_LOCATIONS)
    record["body"][0]["hourly"]["showers"][5] = None
    http_mock.get(FORECAST_URL).mock(return_value=recorded_response(record))

    rain = fetch_series([DENVER, CHICAGO], NOW, client, cache)[DENVER].rain_in_hr

    assert rain[5] is None
    assert None not in rain[:5]


def test_fetch_sends_fifty_locations_per_request(
    http_mock: respx.MockRouter, client: httpx.Client
) -> None:
    route = http_mock.get(FORECAST_URL).mock(side_effect=_repeat_single_location)
    coordinates = [Coordinate(lat=30.0 + index * 0.1, lng=-100.0) for index in range(120)]

    series = fetch_series(coordinates, NOW, client, cache)

    sizes = sorted(len(call.request.url.params["latitude"].split(",")) for call in route.calls)
    assert sizes == [20, 50, 50]
    assert len(series) == 120


def test_fetch_requests_each_snapped_location_once(
    http_mock: respx.MockRouter, client: httpx.Client
) -> None:
    route = http_mock.get(FORECAST_URL).mock(side_effect=_repeat_single_location)

    series = fetch_series(
        [Coordinate(39.71, -104.99), Coordinate(39.74, -105.01)], NOW, client, cache
    )

    assert route.call_count == 1
    assert route.calls.last.request.url.params["latitude"] == "39.7"
    assert list(series) == [DENVER]


def test_fetch_orders_locations_by_lat_lng(
    http_mock: respx.MockRouter, client: httpx.Client
) -> None:
    route = http_mock.get(FORECAST_URL).mock(side_effect=_repeat_single_location)
    unordered = [Coordinate(41.9, -87.6), Coordinate(39.7, -105.0), Coordinate(39.7, -110.0)]

    fetch_series(unordered, NOW, client, cache)

    params = route.calls.last.request.url.params
    assert params["latitude"] == "39.7,39.7,41.9"
    assert params["longitude"] == "-110.0,-105.0,-87.6"


def test_repeat_fetch_is_served_from_cache(
    http_mock: respx.MockRouter, client: httpx.Client
) -> None:
    route = http_mock.get(FORECAST_URL).mock(return_value=recorded_response(TWO_LOCATIONS))

    first = fetch_series([DENVER, CHICAGO], NOW, client, cache)
    second = fetch_series([DENVER, CHICAGO], NOW + timedelta(minutes=30), client, cache)

    assert route.call_count == 1
    assert second == first


def test_cache_expires_with_the_utc_hour(http_mock: respx.MockRouter, client: httpx.Client) -> None:
    route = http_mock.get(FORECAST_URL).mock(return_value=recorded_response(TWO_LOCATIONS))

    fetch_series([DENVER, CHICAGO], NOW, client, cache)
    fetch_series([DENVER, CHICAGO], NOW + timedelta(hours=1), client, cache)

    assert route.call_count == 2
