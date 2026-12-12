from __future__ import annotations

from collections.abc import Sequence

from domain.timeline import RouteTimeline, sample_coordinates
from domain.units import miles_to_meters

SAMPLE_SPACING_MI = 0.5
CELL_SIZE_DEG = 0.01
DUPLICATE_OVERLAP = 0.9

Cell = tuple[int, int]


def route_cells(timeline: RouteTimeline) -> frozenset[Cell]:
    return frozenset(
        (round(coordinate.lat / CELL_SIZE_DEG), round(coordinate.lng / CELL_SIZE_DEG))
        for coordinate in sample_coordinates(timeline, miles_to_meters(SAMPLE_SPACING_MI))
    )


def dilate(cells: frozenset[Cell]) -> frozenset[Cell]:
    return frozenset(
        (lat + d_lat, lng + d_lng)
        for lat, lng in cells
        for d_lat in (-1, 0, 1)
        for d_lng in (-1, 0, 1)
    )


def overlap(candidate_cells: frozenset[Cell], reference_cells_dilated: frozenset[Cell]) -> float:
    if not candidate_cells:
        return 1.0
    return len(candidate_cells & reference_cells_dilated) / len(candidate_cells)


def is_duplicate(candidate: RouteTimeline, kept: Sequence[RouteTimeline]) -> bool:
    candidate_cells = route_cells(candidate)
    return any(
        overlap(candidate_cells, dilate(route_cells(route))) >= DUPLICATE_OVERLAP for route in kept
    )
