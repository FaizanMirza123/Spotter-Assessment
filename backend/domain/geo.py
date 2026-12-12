from __future__ import annotations

import math
from bisect import bisect_left, bisect_right
from collections.abc import Sequence
from dataclasses import dataclass

EARTH_RADIUS_M = 6_371_008.8


@dataclass(frozen=True, slots=True)
class Coordinate:
    lat: float
    lng: float


def haversine_m(a: Coordinate, b: Coordinate) -> float:
    lat_a, lat_b = math.radians(a.lat), math.radians(b.lat)
    d_lat = lat_b - lat_a
    d_lng = math.radians(b.lng - a.lng)
    h = math.sin(d_lat / 2) ** 2 + math.cos(lat_a) * math.cos(lat_b) * math.sin(d_lng / 2) ** 2
    return 2 * EARTH_RADIUS_M * math.asin(min(1.0, math.sqrt(h)))


def initial_bearing_deg(a: Coordinate, b: Coordinate) -> float:
    lat_a, lat_b = math.radians(a.lat), math.radians(b.lat)
    d_lng = math.radians(b.lng - a.lng)
    y = math.sin(d_lng) * math.cos(lat_b)
    x = math.cos(lat_a) * math.sin(lat_b) - math.sin(lat_a) * math.cos(lat_b) * math.cos(d_lng)
    return (math.degrees(math.atan2(y, x)) + 360) % 360


def destination_point(origin: Coordinate, bearing_deg: float, distance_m: float) -> Coordinate:
    angular = distance_m / EARTH_RADIUS_M
    bearing = math.radians(bearing_deg)
    lat_a, lng_a = math.radians(origin.lat), math.radians(origin.lng)
    lat_b = math.asin(
        math.sin(lat_a) * math.cos(angular)
        + math.cos(lat_a) * math.sin(angular) * math.cos(bearing)
    )
    lng_b = lng_a + math.atan2(
        math.sin(bearing) * math.sin(angular) * math.cos(lat_a),
        math.cos(angular) - math.sin(lat_a) * math.sin(lat_b),
    )
    return Coordinate(lat=math.degrees(lat_b), lng=(math.degrees(lng_b) + 540) % 360 - 180)


def cumulative_distances_m(coordinates: Sequence[Coordinate]) -> tuple[float, ...]:
    distances = [0.0]
    for previous, current in zip(coordinates, coordinates[1:], strict=False):
        distances.append(distances[-1] + haversine_m(previous, current))
    return tuple(distances[: len(coordinates)])


def locate(cumulative_m: Sequence[float], distance_m: float) -> tuple[int, float]:
    last = len(cumulative_m) - 1
    if last <= 0 or distance_m <= cumulative_m[0]:
        return 0, 0.0
    if distance_m >= cumulative_m[last]:
        return last, 0.0
    index = bisect_right(cumulative_m, distance_m) - 1
    segment_m = cumulative_m[index + 1] - cumulative_m[index]
    return index, (distance_m - cumulative_m[index]) / segment_m


def interpolate(
    coordinates: Sequence[Coordinate], cumulative_m: Sequence[float], distance_m: float
) -> Coordinate:
    index, fraction = locate(cumulative_m, distance_m)
    start = coordinates[index]
    if fraction == 0.0:
        return start
    end = coordinates[index + 1]
    return Coordinate(
        lat=start.lat + fraction * (end.lat - start.lat),
        lng=start.lng + fraction * (end.lng - start.lng),
    )


def slice_line(
    coordinates: Sequence[Coordinate],
    cumulative_m: Sequence[float],
    start_m: float,
    end_m: float,
) -> tuple[Coordinate, ...]:
    length_m = cumulative_m[-1]
    start = min(max(start_m, 0.0), length_m)
    end = min(max(end_m, start), length_m)
    first_inner = bisect_right(cumulative_m, start)
    after_inner = bisect_left(cumulative_m, end)
    return (
        interpolate(coordinates, cumulative_m, start),
        *coordinates[first_inner:after_inner],
        interpolate(coordinates, cumulative_m, end),
    )
