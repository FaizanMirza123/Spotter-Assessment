from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from domain.checkpoints import Checkpoint
from domain.geo import Coordinate, slice_line
from domain.risk import RiskAssessment, RiskLevel
from domain.timeline import RouteTimeline
from domain.units import meters_to_miles
from domain.weather import WeatherReading


@dataclass(frozen=True, slots=True)
class AssessedCheckpoint:
    checkpoint: Checkpoint
    reading: WeatherReading | None
    assessment: RiskAssessment | None
    unknown_reason: str | None

    @property
    def level(self) -> RiskLevel | None:
        return None if self.assessment is None else self.assessment.level


@dataclass(frozen=True, slots=True)
class RouteSummary:
    no_travel_mi: float
    severe_mi: float
    high_mi: float
    moderate_mi: float
    low_mi: float
    unknown_mi: float
    average_risk: float | None
    max_level: RiskLevel | None


@dataclass(frozen=True, slots=True)
class RiskSegment:
    level: RiskLevel | None
    start_m: float
    end_m: float
    coordinates: tuple[Coordinate, ...]


def summarize(assessed: Sequence[AssessedCheckpoint]) -> RouteSummary:
    miles_by_level = dict.fromkeys(RiskLevel, 0.0)
    unknown_mi = 0.0
    for item in assessed:
        owned_mi = meters_to_miles(item.checkpoint.owned_m)
        if item.level is None:
            unknown_mi += owned_mi
        else:
            miles_by_level[item.level] += owned_mi
    known_mi = sum(miles_by_level.values())
    weighted = sum(level * miles for level, miles in miles_by_level.items())
    return RouteSummary(
        no_travel_mi=miles_by_level[RiskLevel.NO_TRAVEL],
        severe_mi=miles_by_level[RiskLevel.SEVERE],
        high_mi=miles_by_level[RiskLevel.HIGH],
        moderate_mi=miles_by_level[RiskLevel.MODERATE],
        low_mi=miles_by_level[RiskLevel.LOW],
        unknown_mi=unknown_mi,
        average_risk=weighted / known_mi if known_mi > 0 else None,
        max_level=max((item.level for item in assessed if item.level is not None), default=None),
    )


def risk_segments(
    timeline: RouteTimeline, assessed: Sequence[AssessedCheckpoint]
) -> tuple[RiskSegment, ...]:
    return tuple(
        RiskSegment(
            level=item.level,
            start_m=item.checkpoint.owned_start_m,
            end_m=item.checkpoint.owned_end_m,
            coordinates=slice_line(
                timeline.coordinates,
                timeline.cumulative_distance_m,
                item.checkpoint.owned_start_m,
                item.checkpoint.owned_end_m,
            ),
        )
        for item in assessed
    )
