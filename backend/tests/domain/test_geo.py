from __future__ import annotations

import pytest

from domain.geo import (
    Coordinate,
    cumulative_distances_m,
    destination_point,
    haversine_m,
    initial_bearing_deg,
    interpolate,
    slice_line,
)

DENVER = Coordinate(lat=39.7392, lng=-104.9903)
CHICAGO = Coordinate(lat=41.8781, lng=-87.6298)
ONE_DEGREE_AT_EQUATOR_M = 111_195.08


def _equator_line(*longitudes: float) -> tuple[Coordinate, ...]:
    return tuple(Coordinate(lat=0.0, lng=lng) for lng in longitudes)


def _assert_coordinate(actual: Coordinate, lat: float, lng: float) -> None:
    assert actual.lat == pytest.approx(lat, abs=1e-9)
    assert actual.lng == pytest.approx(lng, abs=1e-9)


def test_haversine_denver_to_chicago() -> None:
    assert haversine_m(DENVER, CHICAGO) == pytest.approx(1_477_706, abs=100)


def test_initial_bearing_due_east_on_equator() -> None:
    bearing = initial_bearing_deg(Coordinate(0.0, 0.0), Coordinate(0.0, 1.0))

    assert bearing == pytest.approx(90.0, abs=1e-9)


def test_destination_point_round_trip() -> None:
    destination = destination_point(DENVER, 73.0, 100_000)

    assert haversine_m(DENVER, destination) == pytest.approx(100_000, abs=0.5)
    assert initial_bearing_deg(DENVER, destination) == pytest.approx(73.0, abs=0.01)


def test_cumulative_distances_start_at_zero_and_increase() -> None:
    distances = cumulative_distances_m(_equator_line(0.0, 1.0, 3.0))

    assert distances == pytest.approx(
        (0.0, ONE_DEGREE_AT_EQUATOR_M, 3 * ONE_DEGREE_AT_EQUATOR_M), abs=0.01
    )


def test_interpolate_midpoint_of_segment() -> None:
    line = _equator_line(0.0, 1.0)
    cumulative = cumulative_distances_m(line)

    _assert_coordinate(interpolate(line, cumulative, cumulative[-1] / 2), 0.0, 0.5)


def test_interpolate_clamps_outside_route() -> None:
    line = _equator_line(0.0, 1.0, 2.0)
    cumulative = cumulative_distances_m(line)

    assert interpolate(line, cumulative, -5) == line[0]
    assert interpolate(line, cumulative, cumulative[-1] + 5) == line[-1]


def test_slice_line_adds_interpolated_endpoints() -> None:
    line = _equator_line(0.0, 1.0, 2.0)
    cumulative = cumulative_distances_m(line)
    length = cumulative[-1]

    sliced = slice_line(line, cumulative, 0.25 * length, 0.75 * length)

    assert len(sliced) == 3
    _assert_coordinate(sliced[0], 0.0, 0.5)
    _assert_coordinate(sliced[1], 0.0, 1.0)
    _assert_coordinate(sliced[2], 0.0, 1.5)


def test_slice_line_inside_one_segment_has_two_points() -> None:
    line = _equator_line(0.0, 1.0, 2.0)
    cumulative = cumulative_distances_m(line)
    length = cumulative[-1]

    sliced = slice_line(line, cumulative, 0.1 * length, 0.4 * length)

    assert len(sliced) == 2
    _assert_coordinate(sliced[0], 0.0, 0.2)
    _assert_coordinate(sliced[1], 0.0, 0.8)
