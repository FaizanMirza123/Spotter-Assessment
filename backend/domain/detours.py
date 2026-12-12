from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from domain.geo import Coordinate, destination_point, initial_bearing_deg
from domain.timeline import RouteTimeline, position_at_distance
from domain.units import miles_to_meters

DetourSide = Literal["left", "right"]

DETOUR_PLAN: tuple[tuple[float, DetourSide], ...] = (
    (0.5, "left"),
    (0.5, "right"),
    (0.33, "left"),
    (0.67, "right"),
)
BEARING_WINDOW_FRACTION = 0.05
OFFSET_SHARE_OF_LENGTH = 0.12
MIN_OFFSET_MI = 8
MAX_OFFSET_MI = 100
MAX_LENGTH_RATIO = 1.5


@dataclass(frozen=True, slots=True)
class DetourCandidate:
    fraction: float
    side: DetourSide
    via: Coordinate


def _offset_m(primary_length_m: float) -> float:
    return min(
        max(OFFSET_SHARE_OF_LENGTH * primary_length_m, miles_to_meters(MIN_OFFSET_MI)),
        miles_to_meters(MAX_OFFSET_MI),
    )


def _detour(primary: RouteTimeline, fraction: float, side: DetourSide) -> DetourCandidate:
    length_m = primary.length_m
    anchor = position_at_distance(primary, fraction * length_m)
    before = position_at_distance(primary, (fraction - BEARING_WINDOW_FRACTION) * length_m)
    after = position_at_distance(primary, (fraction + BEARING_WINDOW_FRACTION) * length_m)
    turn_deg = -90 if side == "left" else 90
    via = destination_point(
        anchor, initial_bearing_deg(before, after) + turn_deg, _offset_m(length_m)
    )
    return DetourCandidate(fraction=fraction, side=side, via=via)


def detour_points(primary: RouteTimeline) -> tuple[DetourCandidate, ...]:
    return tuple(_detour(primary, fraction, side) for fraction, side in DETOUR_PLAN)


def is_acceptable_detour_length(detour_length_m: float, primary_length_m: float) -> bool:
    return detour_length_m <= MAX_LENGTH_RATIO * primary_length_m
