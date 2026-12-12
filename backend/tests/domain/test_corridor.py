from __future__ import annotations

from itertools import pairwise

import pytest

from domain.corridor import (
    CELL_SIZES_DEG,
    CORRIDOR_RADIUS_MI,
    MAX_CELLS,
    build_corridor_grid,
    cells_for_size,
    corridor_samples,
)
from domain.geo import Coordinate, haversine_m
from domain.timeline import RouteTimeline
from domain.units import miles_to_meters
from tests.builders import constant_speed_timeline, line_along_equator, line_northbound


def _route(coordinates: tuple[Coordinate, ...]) -> RouteTimeline:
    return constant_speed_timeline(coordinates, speed_mph=60)


SHORT_ROUTE = _route(line_northbound(Coordinate(lat=39.7, lng=-105.0), 20, vertices=5))
LONG_ROUTE = _route(line_along_equator(2_000, vertices=41))


def test_short_route_uses_finest_grid() -> None:
    grid = build_corridor_grid([SHORT_ROUTE])

    assert grid.cell_size_deg == CELL_SIZES_DEG[0]
    assert 0 < len(grid.centers) <= MAX_CELLS


def test_long_route_grows_cells_until_within_limit() -> None:
    grid = build_corridor_grid([LONG_ROUTE])
    smaller_size = CELL_SIZES_DEG[CELL_SIZES_DEG.index(grid.cell_size_deg) - 1]

    assert grid.cell_size_deg > CELL_SIZES_DEG[0]
    assert len(grid.centers) <= MAX_CELLS
    assert len(cells_for_size(corridor_samples([LONG_ROUTE]), smaller_size)) > MAX_CELLS


def test_every_cell_center_within_corridor_radius() -> None:
    grid = build_corridor_grid([SHORT_ROUTE])
    samples = corridor_samples([SHORT_ROUTE])
    radius_m = miles_to_meters(CORRIDOR_RADIUS_MI)

    assert all(
        min(haversine_m(center, sample) for sample in samples) <= radius_m
        for center in grid.centers
    )


@pytest.mark.parametrize("size_deg", CELL_SIZES_DEG)
def test_every_sample_lies_inside_a_selected_cell(size_deg: float) -> None:
    samples = corridor_samples([LONG_ROUTE])
    centers = cells_for_size(samples, size_deg)

    assert all(
        any(
            abs(sample.lat - center.lat) <= size_deg / 2
            and abs(sample.lng - center.lng) <= size_deg / 2
            for center in centers
        )
        for sample in samples
    )


@pytest.mark.parametrize("route", [SHORT_ROUTE, LONG_ROUTE], ids=["short", "long"])
def test_cell_centers_are_grid_aligned(route: RouteTimeline) -> None:
    grid = build_corridor_grid([route])
    size = grid.cell_size_deg

    for center in grid.centers:
        for value in (center.lat, center.lng):
            steps = (value - size / 2) / size
            assert steps == pytest.approx(round(steps), abs=1e-9)


def test_cell_centers_sorted_and_unique() -> None:
    centers = build_corridor_grid([SHORT_ROUTE]).centers
    keys = [(center.lat, center.lng) for center in centers]

    assert all(a < b for a, b in pairwise(keys))
