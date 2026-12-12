from __future__ import annotations

from collections.abc import Iterable, Iterator
from dataclasses import dataclass, field
from datetime import datetime
from itertools import pairwise

import httpx
import pytest
import respx
from django.core.cache import cache

from domain.corridor import MAX_CELLS
from domain.geo import Coordinate
from domain.units import meters_to_miles
from domain.weather import WeatherSeries
from integrations.http import create_client
from integrations.open_meteo import OpenMeteoWeather, snap
from services.trip_planner import UNKNOWN_BEYOND_FORECAST, TripPlan, TripRequest, plan_trip
from tests.fixture_files import load_fixture
from tests.recorded import (
    FakeRouting,
    parsed_recorded_detours,
    parsed_recorded_routes,
    serve_open_meteo,
)

ORIGIN = Coordinate(lat=39.7392, lng=-104.9903)
DESTINATION = Coordinate(lat=41.8781, lng=-87.6298)
INTERVAL_MI = 25
TRIP_WEATHER = load_fixture("open_meteo/trip_denver_chicago.json")


@dataclass
class CountingWeather:
    inner: OpenMeteoWeather
    calls: list[list[Coordinate]] = field(default_factory=list)

    def series_for(
        self, coordinates: Iterable[Coordinate], now_utc: datetime
    ) -> dict[Coordinate, WeatherSeries]:
        requested = list(coordinates)
        self.calls.append(requested)
        return self.inner.series_for(requested, now_utc)


@pytest.fixture
def client() -> Iterator[httpx.Client]:
    with create_client() as http_client:
        yield http_client


@pytest.fixture
def weather_route(http_mock: respx.MockRouter) -> respx.Route:
    return serve_open_meteo(http_mock, TRIP_WEATHER)


@pytest.fixture
def plan_for(
    weather_route: respx.Route,
    client: httpx.Client,
    recorded_now_utc: datetime,
    recorded_departure_utc: datetime,
):
    def plan(load_weight_lb: int = 42_000, weather: CountingWeather | None = None) -> TripPlan:
        request = TripRequest(
            origin=ORIGIN,
            destination=DESTINATION,
            departure_utc=recorded_departure_utc,
            load_weight_lb=load_weight_lb,
            checkpoint_interval_mi=INTERVAL_MI,
        )
        routing = FakeRouting(main=parsed_recorded_routes(), detours=parsed_recorded_detours())
        provider = weather or CountingWeather(OpenMeteoWeather(client=client, cache=cache))
        return plan_trip(request, recorded_now_utc, routing, provider)

    return plan


def test_recommended_route_is_rank_one(plan_for) -> None:
    plan = plan_for()

    (recommended,) = [route for route in plan.routes if route.id == plan.recommended_route_id]
    assert recommended.rank == 1
    assert sorted(route.rank for route in plan.routes) == list(range(1, len(plan.routes) + 1))


def test_checkpoints_are_spaced_by_interval(plan_for) -> None:
    for route in plan_for().routes:
        distances_mi = [meters_to_miles(item.checkpoint.distance_m) for item in route.checkpoints]
        gaps = [b - a for a, b in pairwise(distances_mi[:-1])]
        assert gaps == pytest.approx([INTERVAL_MI] * len(gaps), abs=0.01)
        assert 0 < distances_mi[-1] - distances_mi[-2] <= INTERVAL_MI + 0.01


def test_owned_miles_sum_to_route_length(plan_for) -> None:
    for route in plan_for().routes:
        owned_mi = sum(meters_to_miles(item.checkpoint.owned_m) for item in route.checkpoints)
        assert owned_mi == pytest.approx(meters_to_miles(route.distance_m), abs=0.01)


def test_every_checkpoint_has_reading_or_unknown_reason(plan_for) -> None:
    for route in plan_for().routes:
        for item in route.checkpoints:
            assert (item.reading is None) == (item.unknown_reason == UNKNOWN_BEYOND_FORECAST)


def test_etas_start_at_departure_and_never_decrease(
    plan_for, recorded_departure_utc: datetime
) -> None:
    for route in plan_for().routes:
        etas = [item.checkpoint.eta_utc for item in route.checkpoints]
        assert etas[0] == recorded_departure_utc
        assert all(a <= b for a, b in pairwise(etas))


def test_weather_fetched_once_for_unique_snapped_points(
    plan_for, client: httpx.Client, weather_route: respx.Route
) -> None:
    weather = CountingWeather(OpenMeteoWeather(client=client, cache=cache))

    plan = plan_for(weather=weather)

    checkpoint_points = {
        snap(item.checkpoint.coordinate) for route in plan.routes for item in route.checkpoints
    }
    requested_locations = sum(
        len(call.request.url.params["latitude"].split(",")) for call in weather_route.calls
    )
    assert len(weather.calls) == 1
    assert requested_locations == len(checkpoint_points)


def test_position_samples_end_at_route_duration(plan_for) -> None:
    for route in plan_for().routes:
        assert route.position_samples[0][0] == 0
        assert route.position_samples[-1][0] == pytest.approx(route.duration_s, abs=1)


def test_corridor_grid_respects_cell_limit(plan_for) -> None:
    assert 0 < len(plan_for().corridor.centers) <= MAX_CELLS


def test_heavier_load_never_lowers_checkpoint_risk(plan_for) -> None:
    def levels(plan: TripPlan) -> dict[tuple[str, int], int]:
        return {
            (route.id, item.checkpoint.index): -1 if item.level is None else int(item.level)
            for route in plan.routes
            for item in route.checkpoints
        }

    light = levels(plan_for(load_weight_lb=20_000))
    heavy = levels(plan_for(load_weight_lb=45_000))

    assert light.keys() == heavy.keys()
    assert all(heavy[key] >= light[key] for key in light)
