from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass

from domain.geo import EARTH_RADIUS_M, Coordinate, haversine_m
from domain.timeline import RouteTimeline, sample_coordinates
from domain.units import miles_to_meters

CELL_SIZES_DEG = (0.1, 0.15, 0.2, 0.25, 0.3, 0.4, 0.5, 0.75, 1.0)
CORRIDOR_RADIUS_MI = 30
SAMPLE_SPACING_MI = 5
MAX_CELLS = 250
CENTER_DECIMALS = 6


@dataclass(frozen=True, slots=True)
class CorridorGrid:
    cell_size_deg: float
    centers: tuple[Coordinate, ...]


def corridor_samples(timelines: Sequence[RouteTimeline]) -> tuple[Coordinate, ...]:
    every_m = miles_to_meters(SAMPLE_SPACING_MI)
    return tuple(
        coordinate for timeline in timelines for coordinate in sample_coordinates(timeline, every_m)
    )


def _center(index: int, size_deg: float) -> float:
    return round((index + 0.5) * size_deg, CENTER_DECIMALS)


def _index_range(value_deg: float, radius_deg: float, size_deg: float) -> range:
    return range(
        math.floor((value_deg - radius_deg) / size_deg) - 1,
        math.floor((value_deg + radius_deg) / size_deg) + 2,
    )


def cells_for_size(samples: Sequence[Coordinate], size_deg: float) -> tuple[Coordinate, ...]:
    radius_m = miles_to_meters(CORRIDOR_RADIUS_MI)
    radius_lat_deg = math.degrees(radius_m / EARTH_RADIUS_M)
    selected: set[tuple[int, int]] = set()
    for sample in samples:
        # Coarse grids can place every centre beyond the radius; the containing cell keeps
        # each sample covered.
        selected.add((math.floor(sample.lat / size_deg), math.floor(sample.lng / size_deg)))
        widest_lat = min(abs(sample.lat) + radius_lat_deg, 89.0)
        radius_lng_deg = radius_lat_deg / math.cos(math.radians(widest_lat))
        for lat_index in _index_range(sample.lat, radius_lat_deg, size_deg):
            for lng_index in _index_range(sample.lng, radius_lng_deg, size_deg):
                cell = (lat_index, lng_index)
                if cell in selected:
                    continue
                center = Coordinate(_center(lat_index, size_deg), _center(lng_index, size_deg))
                if haversine_m(sample, center) <= radius_m:
                    selected.add(cell)
    return tuple(
        Coordinate(_center(lat_index, size_deg), _center(lng_index, size_deg))
        for lat_index, lng_index in sorted(selected)
    )


def build_corridor_grid(timelines: Sequence[RouteTimeline]) -> CorridorGrid:
    samples = corridor_samples(timelines)
    centers: tuple[Coordinate, ...] = ()
    for size_deg in CELL_SIZES_DEG:
        centers = cells_for_size(samples, size_deg)
        if len(centers) <= MAX_CELLS:
            return CorridorGrid(cell_size_deg=size_deg, centers=centers)
    return CorridorGrid(cell_size_deg=CELL_SIZES_DEG[-1], centers=centers)
