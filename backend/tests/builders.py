from __future__ import annotations

import math
from datetime import UTC, datetime, timedelta

from domain.geo import EARTH_RADIUS_M, Coordinate, cumulative_distances_m
from domain.timeline import RouteTimeline, SectionInput, SpanInput, build_timeline
from domain.units import miles_to_meters
from domain.weather import WeatherReading

DEPARTURE_UTC = datetime(2026, 12, 13, 15, 0, tzinfo=UTC)


def _arc_deg(length_mi: float) -> float:
    return math.degrees(miles_to_meters(length_mi) / EARTH_RADIUS_M)


def line_along_equator(length_mi: float, vertices: int = 2) -> tuple[Coordinate, ...]:
    end_lng = _arc_deg(length_mi)
    return tuple(
        Coordinate(lat=0.0, lng=end_lng * index / (vertices - 1)) for index in range(vertices)
    )


def line_northbound(
    start: Coordinate, length_mi: float, vertices: int = 2
) -> tuple[Coordinate, ...]:
    span_deg = _arc_deg(length_mi)
    return tuple(
        Coordinate(lat=start.lat + span_deg * index / (vertices - 1), lng=start.lng)
        for index in range(vertices)
    )


def constant_speed_timeline(coordinates: tuple[Coordinate, ...], speed_mph: float) -> RouteTimeline:
    length_m = cumulative_distances_m(coordinates)[-1]
    duration_s = length_m / miles_to_meters(speed_mph) * 3600
    section = SectionInput(
        coordinates=coordinates,
        spans=(SpanInput(offset=0, duration_s=duration_s),),
        departure_utc=DEPARTURE_UTC,
        arrival_utc=DEPARTURE_UTC + timedelta(seconds=duration_s),
    )
    return build_timeline([section])


def reading(
    gust: float | None = None,
    wind: float | None = None,
    rain: float | None = None,
    snow: float | None = None,
    at: datetime = DEPARTURE_UTC,
) -> WeatherReading:
    return WeatherReading(
        time_utc=at, wind_mph=wind, gust_mph=gust, rain_in_hr=rain, snow_in_hr=snow
    )
