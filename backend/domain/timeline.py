from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime

from domain.geo import Coordinate, cumulative_distances_m, haversine_m, interpolate, locate

SAMPLE_END_TOLERANCE_M = 1.0


@dataclass(frozen=True, slots=True)
class SpanInput:
    offset: int
    duration_s: float


@dataclass(frozen=True, slots=True)
class SectionInput:
    coordinates: tuple[Coordinate, ...]
    spans: tuple[SpanInput, ...]
    departure_utc: datetime
    arrival_utc: datetime


@dataclass(frozen=True, slots=True)
class RouteTimeline:
    coordinates: tuple[Coordinate, ...]
    cumulative_distance_m: tuple[float, ...]
    cumulative_time_s: tuple[float, ...]

    @property
    def length_m(self) -> float:
        return self.cumulative_distance_m[-1]

    @property
    def duration_s(self) -> float:
        return self.cumulative_time_s[-1]


def _segment_durations(section: SectionInput) -> tuple[list[float], float]:
    coordinates = section.coordinates
    last_index = len(coordinates) - 1
    durations = [0.0] * last_index
    lead_s = 0.0
    spans = sorted(section.spans, key=lambda span: span.offset)
    for position, span in enumerate(spans):
        if not 0 <= span.offset <= last_index:
            raise ValueError(f"span offset {span.offset} is outside the section polyline")
        end = spans[position + 1].offset if position + 1 < len(spans) else last_index
        lengths = [haversine_m(coordinates[i], coordinates[i + 1]) for i in range(span.offset, end)]
        total_m = sum(lengths)
        if total_m > 0:
            for index, length_m in enumerate(lengths, start=span.offset):
                durations[index] += span.duration_s * length_m / total_m
        elif end > 0:
            durations[end - 1] += span.duration_s
        else:
            lead_s += span.duration_s
    return durations, lead_s


def build_timeline(sections: Sequence[SectionInput]) -> RouteTimeline:
    if not sections:
        raise ValueError("a route needs at least one section")
    coordinates: list[Coordinate] = []
    times: list[float] = []
    previous_arrival: datetime | None = None
    for section in sections:
        if not section.coordinates:
            raise ValueError("a section needs at least one coordinate")
        durations, lead_s = _segment_durations(section)
        wait_s = (
            0.0
            if previous_arrival is None
            else max(0.0, (section.departure_utc - previous_arrival).total_seconds())
        )
        section_times = [(times[-1] if times else 0.0) + wait_s + lead_s]
        for duration_s in durations:
            section_times.append(section_times[-1] + duration_s)
        section_coordinates = list(section.coordinates)
        if coordinates and coordinates[-1] == section_coordinates[0]:
            section_coordinates, section_times = section_coordinates[1:], section_times[1:]
        coordinates.extend(section_coordinates)
        times.extend(section_times)
        previous_arrival = section.arrival_utc
    return RouteTimeline(
        coordinates=tuple(coordinates),
        cumulative_distance_m=cumulative_distances_m(coordinates),
        cumulative_time_s=tuple(times),
    )


def time_at_distance(timeline: RouteTimeline, distance_m: float) -> float:
    index, fraction = locate(timeline.cumulative_distance_m, distance_m)
    times = timeline.cumulative_time_s
    if fraction == 0.0:
        return times[index]
    return times[index] + fraction * (times[index + 1] - times[index])


def position_at_distance(timeline: RouteTimeline, distance_m: float) -> Coordinate:
    return interpolate(timeline.coordinates, timeline.cumulative_distance_m, distance_m)


def _sample_distances(length_m: float, every_m: float) -> list[float]:
    if every_m <= 0:
        raise ValueError("sample spacing must be positive")
    distances: list[float] = []
    step = 0
    while step * every_m < length_m - SAMPLE_END_TOLERANCE_M:
        distances.append(step * every_m)
        step += 1
    distances.append(length_m)
    return distances


def sample_coordinates(timeline: RouteTimeline, every_m: float) -> tuple[Coordinate, ...]:
    return tuple(
        position_at_distance(timeline, distance_m)
        for distance_m in _sample_distances(timeline.length_m, every_m)
    )


def position_samples(
    timeline: RouteTimeline, every_m: float
) -> tuple[tuple[float, Coordinate], ...]:
    return tuple(
        (time_at_distance(timeline, distance_m), position_at_distance(timeline, distance_m))
        for distance_m in _sample_distances(timeline.length_m, every_m)
    )
