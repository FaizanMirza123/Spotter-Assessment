from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta

from domain.geo import Coordinate
from domain.risk import RiskLevel, assess_reading
from domain.units import ceil_to_hour
from domain.weather import WeatherReading, WeatherSeries, reading_at
from services.providers import WeatherProvider

FRAME_COUNT = 49


@dataclass(frozen=True, slots=True)
class CorridorRequest:
    departure_utc: datetime
    load_weight_lb: int
    cells: tuple[Coordinate, ...]


@dataclass(frozen=True, slots=True)
class CorridorCell:
    coordinate: Coordinate
    risk: tuple[RiskLevel | None, ...]
    gust_mph: tuple[float | None, ...]
    rain_in_hr: tuple[float | None, ...]
    snow_in_hr: tuple[float | None, ...]


@dataclass(frozen=True, slots=True)
class CorridorWeather:
    frame_times: tuple[datetime, ...]
    cells: tuple[CorridorCell, ...]


def frame_times(departure_utc: datetime) -> tuple[datetime, ...]:
    first = ceil_to_hour(departure_utc)
    return tuple(first + timedelta(hours=offset) for offset in range(FRAME_COUNT))


def _cell(
    coordinate: Coordinate,
    series: WeatherSeries | None,
    frames: Sequence[datetime],
    load_weight_lb: int,
) -> CorridorCell:
    readings: list[WeatherReading | None] = [
        None if series is None else reading_at(series, frame) for frame in frames
    ]
    return CorridorCell(
        coordinate=coordinate,
        risk=tuple(
            None if reading is None else assess_reading(reading, load_weight_lb).level
            for reading in readings
        ),
        gust_mph=tuple(None if reading is None else reading.gust_mph for reading in readings),
        rain_in_hr=tuple(None if reading is None else reading.rain_in_hr for reading in readings),
        snow_in_hr=tuple(None if reading is None else reading.snow_in_hr for reading in readings),
    )


def corridor_weather(
    request: CorridorRequest, now_utc: datetime, weather: WeatherProvider
) -> CorridorWeather:
    frames = frame_times(request.departure_utc)
    series = weather.series_for(request.cells, now_utc)
    return CorridorWeather(
        frame_times=frames,
        cells=tuple(
            _cell(cell, series.get(cell), frames, request.load_weight_lb) for cell in request.cells
        ),
    )
