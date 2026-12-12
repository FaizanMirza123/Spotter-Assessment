from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace
from datetime import datetime, timedelta

from domain.checkpoints import Checkpoint, place_checkpoints
from domain.corridor import CorridorGrid, build_corridor_grid
from domain.geo import Coordinate
from domain.ranking import (
    RankedRoute,
    all_routes_no_travel_notice,
    rank_routes,
    recommendation_reason,
)
from domain.risk import assess_reading
from domain.routes import RouteSource
from domain.simplify import simplify_coordinates
from domain.summary import AssessedCheckpoint, RiskSegment, RouteSummary, risk_segments, summarize
from domain.timeline import position_samples
from domain.units import miles_to_meters
from domain.weather import WeatherSeries, reading_at
from services.providers import RoutingProvider, WeatherProvider
from services.route_options import RouteOption, get_route_options

UNKNOWN_BEYOND_FORECAST = "beyond_forecast"
UNKNOWN_MISSING_DATA = "missing_data"
POSITION_SAMPLE_SPACING_MI = 1


@dataclass(frozen=True, slots=True)
class TripRequest:
    origin: Coordinate
    destination: Coordinate
    departure_utc: datetime
    load_weight_lb: int
    checkpoint_interval_mi: int


@dataclass(frozen=True, slots=True)
class PlannedRoute:
    id: str
    label: str
    source: RouteSource
    rank: int
    distance_m: float
    duration_s: float
    arrival_utc: datetime
    geometry: tuple[Coordinate, ...]
    risk_segments: tuple[RiskSegment, ...]
    position_samples: tuple[tuple[float, Coordinate], ...]
    summary: RouteSummary
    checkpoints: tuple[AssessedCheckpoint, ...]


@dataclass(frozen=True, slots=True)
class TripPlan:
    request: TripRequest
    recommended_route_id: str
    recommendation_reason: str
    notices: tuple[str, ...]
    routes: tuple[PlannedRoute, ...]
    corridor: CorridorGrid


def _assess(
    checkpoint: Checkpoint, series: WeatherSeries | None, load_weight_lb: int
) -> AssessedCheckpoint:
    reading = None if series is None else reading_at(series, checkpoint.eta_utc)
    if reading is None:
        return AssessedCheckpoint(checkpoint, None, None, UNKNOWN_BEYOND_FORECAST)
    assessment = assess_reading(reading, load_weight_lb)
    reason = UNKNOWN_MISSING_DATA if assessment.level is None else None
    return AssessedCheckpoint(checkpoint, reading, assessment, reason)


def _planned_route(
    option: RouteOption,
    rank: int,
    assessed: tuple[AssessedCheckpoint, ...],
    summary: RouteSummary,
    departure_utc: datetime,
) -> PlannedRoute:
    timeline = option.candidate.timeline
    return PlannedRoute(
        id=option.id,
        label=option.label,
        source=option.candidate.source,
        rank=rank,
        distance_m=timeline.length_m,
        duration_s=timeline.duration_s,
        arrival_utc=departure_utc + timedelta(seconds=timeline.duration_s),
        geometry=simplify_coordinates(timeline.coordinates),
        risk_segments=tuple(
            replace(segment, coordinates=simplify_coordinates(segment.coordinates))
            for segment in risk_segments(timeline, assessed)
        ),
        position_samples=position_samples(timeline, miles_to_meters(POSITION_SAMPLE_SPACING_MI)),
        summary=summary,
        checkpoints=assessed,
    )


def _rank(
    options: Sequence[RouteOption], summaries: Mapping[str, RouteSummary]
) -> list[RankedRoute]:
    return rank_routes(
        [
            RankedRoute(
                route_key=option.id,
                label=option.label,
                summary=summaries[option.id],
                duration_s=option.candidate.timeline.duration_s,
                here_order=order,
            )
            for order, option in enumerate(options)
        ]
    )


def plan_trip(
    request: TripRequest,
    now_utc: datetime,
    routing: RoutingProvider,
    weather: WeatherProvider,
) -> TripPlan:
    options = get_route_options(
        request.origin,
        request.destination,
        request.departure_utc,
        request.load_weight_lb,
        routing,
    )
    checkpoints = {
        option.id: place_checkpoints(
            option.candidate.timeline, request.checkpoint_interval_mi, request.departure_utc
        )
        for option in options.routes
    }
    series = weather.series_for(
        [checkpoint.coordinate for route in checkpoints.values() for checkpoint in route],
        now_utc,
    )
    assessed = {
        route_id: tuple(
            _assess(checkpoint, series.get(checkpoint.coordinate), request.load_weight_lb)
            for checkpoint in route
        )
        for route_id, route in checkpoints.items()
    }
    summaries = {route_id: summarize(items) for route_id, items in assessed.items()}
    ranked = _rank(options.routes, summaries)
    ranks = {route.route_key: position for position, route in enumerate(ranked, start=1)}
    no_travel_notice = all_routes_no_travel_notice(ranked)
    return TripPlan(
        request=request,
        recommended_route_id=ranked[0].route_key,
        recommendation_reason=recommendation_reason(ranked),
        notices=options.notices + ((no_travel_notice,) if no_travel_notice else ()),
        routes=tuple(
            _planned_route(
                option,
                ranks[option.id],
                assessed[option.id],
                summaries[option.id],
                request.departure_utc,
            )
            for option in options.routes
        ),
        corridor=build_corridor_grid([option.candidate.timeline for option in options.routes]),
    )
