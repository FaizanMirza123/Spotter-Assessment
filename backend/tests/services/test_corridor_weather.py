from __future__ import annotations

from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any

import httpx
import pytest
import respx
from django.core.cache import cache

from domain.geo import Coordinate
from domain.risk import RiskLevel
from domain.weather import WeatherSeries
from integrations.http import create_client
from integrations.open_meteo import OpenMeteoWeather
from services.corridor_weather import (
    FRAME_COUNT,
    CorridorRequest,
    CorridorWeather,
    corridor_weather,
)
from tests.builders import hourly_series
from tests.fixture_files import load_fixture
from tests.recorded import serve_open_meteo

CORRIDOR_WEATHER = load_fixture("open_meteo/corridor_denver_chicago.json")
CELL = Coordinate(lat=40.2, lng=-100.2)


@dataclass(frozen=True)
class FixedWeather:
    series: WeatherSeries

    def series_for(
        self, coordinates: Iterable[Coordinate], now_utc: datetime
    ) -> dict[Coordinate, WeatherSeries]:
        return {coordinate: self.series for coordinate in coordinates}


@pytest.fixture
def client() -> Iterator[httpx.Client]:
    with create_client() as http_client:
        yield http_client


@pytest.fixture
def recorded_cells(recording: dict[str, Any]) -> tuple[Coordinate, ...]:
    return tuple(Coordinate(lat=lat, lng=lng) for lng, lat in recording["corridor_cells"])


def _recorded_corridor(
    http_mock: respx.MockRouter,
    client: httpx.Client,
    cells: tuple[Coordinate, ...],
    departure_utc: datetime,
    now_utc: datetime,
) -> CorridorWeather:
    serve_open_meteo(http_mock, CORRIDOR_WEATHER)
    request = CorridorRequest(departure_utc=departure_utc, load_weight_lb=42_000, cells=cells)
    return corridor_weather(request, now_utc, OpenMeteoWeather(client=client, cache=cache))


def test_frames_are_49_hours_from_ceil_departure(
    http_mock: respx.MockRouter,
    client: httpx.Client,
    recorded_cells: tuple[Coordinate, ...],
    recorded_departure_utc: datetime,
    recorded_now_utc: datetime,
) -> None:
    departure = recorded_departure_utc + timedelta(minutes=20)

    result = _recorded_corridor(http_mock, client, recorded_cells, departure, recorded_now_utc)

    first = recorded_departure_utc + timedelta(hours=1)
    assert result.frame_times == tuple(first + timedelta(hours=k) for k in range(FRAME_COUNT))


def test_every_cell_has_49_values_per_variable(
    http_mock: respx.MockRouter,
    client: httpx.Client,
    recorded_cells: tuple[Coordinate, ...],
    recorded_departure_utc: datetime,
    recorded_now_utc: datetime,
) -> None:
    result = _recorded_corridor(
        http_mock, client, recorded_cells, recorded_departure_utc, recorded_now_utc
    )

    assert [cell.coordinate for cell in result.cells] == list(recorded_cells)
    for cell in result.cells:
        for values in (cell.risk, cell.gust_mph, cell.rain_in_hr, cell.snow_in_hr):
            assert len(values) == FRAME_COUNT
        assert None not in cell.risk


@pytest.mark.parametrize(
    ("load_weight_lb", "expected"),
    [(25_000, RiskLevel.SEVERE), (35_000, RiskLevel.NO_TRAVEL)],
)
def test_load_weight_changes_combined_risk(
    recorded_departure_utc: datetime, load_weight_lb: int, expected: RiskLevel
) -> None:
    weather = FixedWeather(
        hourly_series(recorded_departure_utc, FRAME_COUNT, gust=50, rain=0.0, snow=0.0)
    )
    request = CorridorRequest(
        departure_utc=recorded_departure_utc, load_weight_lb=load_weight_lb, cells=(CELL,)
    )

    (cell,) = corridor_weather(request, recorded_departure_utc, weather).cells

    assert cell.risk == (expected,) * FRAME_COUNT
    assert cell.gust_mph == (50,) * FRAME_COUNT


def test_hours_beyond_series_are_unknown(recorded_departure_utc: datetime) -> None:
    weather = FixedWeather(hourly_series(recorded_departure_utc, 10, gust=10, rain=0.0, snow=0.0))
    request = CorridorRequest(
        departure_utc=recorded_departure_utc, load_weight_lb=42_000, cells=(CELL,)
    )

    (cell,) = corridor_weather(request, recorded_departure_utc, weather).cells

    assert cell.risk == (RiskLevel.LOW,) * 10 + (None,) * (FRAME_COUNT - 10)
    assert cell.gust_mph[10:] == (None,) * (FRAME_COUNT - 10)
    assert cell.rain_in_hr[10:] == (None,) * (FRAME_COUNT - 10)
