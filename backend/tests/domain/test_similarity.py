from __future__ import annotations

import pytest

from domain.geo import Coordinate
from domain.similarity import dilate, is_duplicate, overlap, route_cells
from domain.timeline import RouteTimeline
from tests.builders import constant_speed_timeline, line_along_equator, line_northbound

ONE_MILE_DEG = line_along_equator(1)[-1].lng


def _timeline(coordinates: tuple[Coordinate, ...]) -> RouteTimeline:
    return constant_speed_timeline(coordinates, speed_mph=60)


def _equator_at_miles(*miles: float) -> tuple[Coordinate, ...]:
    return tuple(Coordinate(lat=0.0, lng=mile * ONE_MILE_DEG) for mile in miles)


def test_identical_routes_are_duplicates() -> None:
    route = _timeline(line_along_equator(100, vertices=11))

    assert is_duplicate(route, [route])


def test_same_road_with_different_vertices_is_duplicate() -> None:
    reference = _timeline(_equator_at_miles(*range(101)))
    shifted = _timeline(_equator_at_miles(0, *(mile + 0.25 for mile in range(100)), 100))

    assert is_duplicate(shifted, [reference])


def test_parallel_route_five_miles_away_is_distinct() -> None:
    reference = _timeline(line_along_equator(100, vertices=11))
    parallel = _timeline(
        tuple(Coordinate(lat=5 * ONE_MILE_DEG, lng=c.lng) for c in reference.coordinates)
    )

    assert not is_duplicate(parallel, [reference])


def test_route_sharing_eighty_percent_is_distinct() -> None:
    reference = _timeline(_equator_at_miles(*range(101)))
    branch_start = Coordinate(lat=0.0, lng=80 * ONE_MILE_DEG)
    diverging = _timeline(
        _equator_at_miles(*range(80)) + line_northbound(branch_start, 20, vertices=21)
    )

    shared = overlap(route_cells(diverging), dilate(route_cells(reference)))

    assert shared == pytest.approx(0.8, abs=0.05)
    assert not is_duplicate(diverging, [reference])
