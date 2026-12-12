from __future__ import annotations

import math
from datetime import UTC, datetime, timedelta

from domain.checkpoints import Checkpoint
from domain.geo import EARTH_RADIUS_M, Coordinate, cumulative_distances_m
from domain.ranking import RankedRoute
from domain.risk import RiskAssessment, RiskLevel
from domain.summary import AssessedCheckpoint, RouteSummary
from domain.timeline import RouteTimeline, SectionInput, SpanInput, build_timeline
from domain.units import miles_to_meters
from domain.weather import WeatherReading, WeatherSeries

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


def hourly_series(
    start: datetime,
    hours: int,
    gust: float | None = None,
    wind: float | None = None,
    rain: float | None = None,
    snow: float | None = None,
) -> WeatherSeries:
    first_unix = int(start.timestamp())
    return WeatherSeries(
        times_unix=tuple(first_unix + hour * 3600 for hour in range(hours)),
        wind_mph=(wind,) * hours,
        gust_mph=(gust,) * hours,
        rain_in_hr=(rain,) * hours,
        snow_in_hr=(snow,) * hours,
    )


def assess_checkpoint(checkpoint: Checkpoint, level: RiskLevel | None) -> AssessedCheckpoint:
    if level is None:
        return AssessedCheckpoint(
            checkpoint=checkpoint, reading=None, assessment=None, unknown_reason="beyond_forecast"
        )
    assessment = RiskAssessment(
        level=level,
        wind_level=level,
        rain_level=None,
        snow_level=None,
        wind_metric="gust",
        load_rule_applied=None,
        drivers=("wind",) if level >= RiskLevel.MODERATE else (),
    )
    return AssessedCheckpoint(
        checkpoint=checkpoint, reading=None, assessment=assessment, unknown_reason=None
    )


def assessed(level: RiskLevel | None, owned_mi: float) -> AssessedCheckpoint:
    checkpoint = Checkpoint(
        index=0,
        distance_m=0.0,
        owned_start_m=0.0,
        owned_end_m=miles_to_meters(owned_mi),
        coordinate=Coordinate(lat=0.0, lng=0.0),
        eta_utc=DEPARTURE_UTC,
    )
    return assess_checkpoint(checkpoint, level)


def ranked(
    label: str,
    no_travel: float = 0,
    severe: float = 0,
    high: float = 0,
    average: float | None = 0.0,
    duration_s: float = 0,
    here_order: int = 0,
) -> RankedRoute:
    summary = RouteSummary(
        no_travel_mi=no_travel,
        severe_mi=severe,
        high_mi=high,
        moderate_mi=0.0,
        low_mi=0.0,
        unknown_mi=0.0,
        average_risk=average,
        max_level=None,
    )
    return RankedRoute(
        route_key=label, label=label, summary=summary, duration_s=duration_s, here_order=here_order
    )
