from __future__ import annotations

from collections.abc import Sequence

from shapely import LineString

from domain.geo import Coordinate

DEFAULT_TOLERANCE_DEG = 0.0005


def simplify_coordinates(
    coordinates: Sequence[Coordinate], tolerance_deg: float = DEFAULT_TOLERANCE_DEG
) -> tuple[Coordinate, ...]:
    if len(coordinates) < 3:
        return tuple(coordinates)
    line = LineString([(coordinate.lng, coordinate.lat) for coordinate in coordinates])
    simplified = line.simplify(tolerance_deg, preserve_topology=False)
    return tuple(Coordinate(lat=lat, lng=lng) for lng, lat in simplified.coords)
