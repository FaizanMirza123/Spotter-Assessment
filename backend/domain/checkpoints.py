from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import datetime, timedelta
from itertools import pairwise

from domain.geo import Coordinate
from domain.timeline import RouteTimeline, position_at_distance, time_at_distance
from domain.units import miles_to_meters

DESTINATION_MIN_GAP_MI = 0.1


@dataclass(frozen=True, slots=True)
class Checkpoint:
    index: int
    distance_m: float
    owned_start_m: float
    owned_end_m: float
    coordinate: Coordinate
    eta_utc: datetime

    @property
    def owned_m(self) -> float:
        return self.owned_end_m - self.owned_start_m


def _checkpoint_distances(length_m: float, interval_m: float) -> list[float]:
    distances = [step * interval_m for step in range(math.floor(length_m / interval_m) + 1)]
    if length_m - distances[-1] > miles_to_meters(DESTINATION_MIN_GAP_MI):
        distances.append(length_m)
    return distances


def place_checkpoints(
    timeline: RouteTimeline, interval_mi: float, departure_utc: datetime
) -> tuple[Checkpoint, ...]:
    if interval_mi <= 0:
        raise ValueError("checkpoint interval must be positive")
    length_m = timeline.length_m
    distances = _checkpoint_distances(length_m, miles_to_meters(interval_mi))
    boundaries = [0.0, *((a + b) / 2 for a, b in pairwise(distances)), length_m]
    return tuple(
        Checkpoint(
            index=index,
            distance_m=distance_m,
            owned_start_m=boundaries[index],
            owned_end_m=boundaries[index + 1],
            coordinate=position_at_distance(timeline, distance_m),
            eta_utc=departure_utc + timedelta(seconds=time_at_distance(timeline, distance_m)),
        )
        for index, distance_m in enumerate(distances)
    )
