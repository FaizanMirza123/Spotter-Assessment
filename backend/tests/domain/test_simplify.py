from __future__ import annotations

from domain.geo import Coordinate
from domain.simplify import simplify_coordinates


def test_simplify_drops_collinear_vertices() -> None:
    line = (Coordinate(0.0, 0.0), Coordinate(0.0, 0.5), Coordinate(0.0, 1.0))

    assert simplify_coordinates(line) == (Coordinate(0.0, 0.0), Coordinate(0.0, 1.0))


def test_simplify_keeps_lines_shorter_than_three_points() -> None:
    line = (Coordinate(0.0, 0.0), Coordinate(0.0, 0.00001))

    assert simplify_coordinates(line) == line


def test_simplify_keeps_real_corner() -> None:
    line = (Coordinate(0.0, 0.0), Coordinate(0.0, 1.0), Coordinate(1.0, 1.0))

    assert simplify_coordinates(line) == line
