from __future__ import annotations

import pytest

from domain.detours import detour_points, is_acceptable_detour_length
from domain.geo import Coordinate, haversine_m
from domain.timeline import RouteTimeline, position_at_distance
from domain.units import meters_to_miles
from tests.builders import constant_speed_timeline, line_along_equator, line_northbound


def _equator_route(length_mi: float) -> RouteTimeline:
    return constant_speed_timeline(line_along_equator(length_mi, vertices=11), speed_mph=60)


def _offset_mi(route: RouteTimeline) -> float:
    first = detour_points(route)[0]
    anchor = position_at_distance(route, first.fraction * route.length_m)
    return meters_to_miles(haversine_m(anchor, first.via))


def test_candidates_follow_documented_order() -> None:
    candidates = detour_points(_equator_route(300))

    assert [(c.fraction, c.side) for c in candidates] == [
        (0.5, "left"),
        (0.5, "right"),
        (0.33, "left"),
        (0.67, "right"),
    ]


def test_offset_is_clamped_to_minimum() -> None:
    assert _offset_mi(_equator_route(40)) == pytest.approx(8, abs=0.01)


def test_offset_is_clamped_to_maximum() -> None:
    assert _offset_mi(_equator_route(1_000)) == pytest.approx(100, abs=0.01)


def test_offset_scales_with_route_length() -> None:
    assert _offset_mi(_equator_route(300)) == pytest.approx(36, abs=0.01)


def test_left_and_right_are_on_opposite_sides() -> None:
    northbound = constant_speed_timeline(
        line_northbound(Coordinate(lat=30.0, lng=0.0), 300, vertices=11), speed_mph=60
    )

    candidates = detour_points(northbound)

    assert [c.via.lng < 0 for c in candidates] == [True, False, True, False]
    assert [c.via.lng > 0 for c in candidates] == [False, True, False, True]


def test_detour_length_limit() -> None:
    assert is_acceptable_detour_length(1_500.0, 1_000.0)
    assert not is_acceptable_detour_length(1_501.0, 1_000.0)
