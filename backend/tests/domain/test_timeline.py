from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

from domain.geo import Coordinate
from domain.timeline import (
    SectionInput,
    SpanInput,
    build_timeline,
    position_samples,
    time_at_distance,
)
from domain.units import miles_to_meters
from tests.builders import constant_speed_timeline, line_along_equator

DEPARTURE = datetime(2026, 12, 13, 15, 0, tzinfo=UTC)


def _equator(*longitudes: float) -> tuple[Coordinate, ...]:
    return tuple(Coordinate(lat=0.0, lng=lng) for lng in longitudes)


def _section(
    coordinates: tuple[Coordinate, ...],
    spans: tuple[SpanInput, ...],
    departure_offset_s: float = 0.0,
) -> SectionInput:
    departure = DEPARTURE + timedelta(seconds=departure_offset_s)
    total_s = sum(span.duration_s for span in spans)
    return SectionInput(
        coordinates=coordinates,
        spans=spans,
        departure_utc=departure,
        arrival_utc=departure + timedelta(seconds=total_s),
    )


def test_span_duration_split_by_segment_length() -> None:
    timeline = build_timeline([_section(_equator(0, 1, 3), (SpanInput(0, 300),))])

    assert timeline.cumulative_time_s == pytest.approx((0, 100, 300), abs=1e-6)


def test_each_span_keeps_its_own_duration() -> None:
    spans = (SpanInput(0, 100), SpanInput(1, 50))
    timeline = build_timeline([_section(_equator(0, 1, 3), spans)])

    assert timeline.cumulative_time_s == pytest.approx((0, 100, 150), abs=1e-6)


def test_zero_length_span_adds_time_at_its_end_vertex() -> None:
    spans = (SpanInput(0, 100), SpanInput(1, 30), SpanInput(2, 100))
    timeline = build_timeline([_section(_equator(0, 1, 1, 2), spans)])

    assert timeline.cumulative_time_s == pytest.approx((0, 100, 130, 230), abs=1e-6)


def test_sections_join_without_duplicate_vertex() -> None:
    first = _section(_equator(0, 1), (SpanInput(0, 100),))
    second = _section(_equator(1, 2, 3), (SpanInput(0, 200),), departure_offset_s=100)

    timeline = build_timeline([first, second])

    assert timeline.coordinates == _equator(0, 1, 2, 3)
    assert timeline.cumulative_time_s == pytest.approx((0, 100, 200, 300), abs=1e-6)


def test_wait_between_sections_is_added() -> None:
    first = _section(_equator(0, 1), (SpanInput(0, 100),))
    second = _section(_equator(1, 2), (SpanInput(0, 100),), departure_offset_s=100 + 300)

    timeline = build_timeline([first, second])

    assert timeline.cumulative_time_s == pytest.approx((0, 100, 500), abs=1e-6)


def test_time_at_distance_interpolates_and_clamps() -> None:
    timeline = build_timeline([_section(_equator(0, 1, 3), (SpanInput(0, 300),))])
    length = timeline.length_m

    assert time_at_distance(timeline, length / 2) == pytest.approx(150, abs=1e-6)
    assert time_at_distance(timeline, -10) == 0
    assert time_at_distance(timeline, length + 10) == pytest.approx(300, abs=1e-6)


def test_position_samples_include_destination() -> None:
    line = line_along_equator(3, vertices=4)
    timeline = constant_speed_timeline(line, speed_mph=60)

    samples = position_samples(timeline, miles_to_meters(1))

    assert len(samples) == 4
    assert samples[-1][1] == line[-1]
    times = [time_s for time_s, _ in samples]
    assert times == sorted(set(times))
