from __future__ import annotations

from itertools import pairwise

import pytest

from domain.checkpoints import place_checkpoints
from domain.risk import RiskLevel
from domain.summary import risk_segments, summarize
from tests.builders import (
    DEPARTURE_UTC,
    assess_checkpoint,
    assessed,
    constant_speed_timeline,
    line_along_equator,
)


def test_summary_adds_owned_miles_per_level() -> None:
    summary = summarize(
        [
            assessed(RiskLevel.LOW, 10),
            assessed(RiskLevel.MODERATE, 5),
            assessed(RiskLevel.HIGH, 7.5),
            assessed(RiskLevel.SEVERE, 2.5),
            assessed(RiskLevel.NO_TRAVEL, 1),
            assessed(RiskLevel.LOW, 4),
        ]
    )

    assert summary.low_mi == pytest.approx(14)
    assert summary.moderate_mi == pytest.approx(5)
    assert summary.high_mi == pytest.approx(7.5)
    assert summary.severe_mi == pytest.approx(2.5)
    assert summary.no_travel_mi == pytest.approx(1)
    assert summary.unknown_mi == 0
    assert summary.max_level is RiskLevel.NO_TRAVEL


def test_average_risk_is_distance_weighted() -> None:
    summary = summarize([assessed(RiskLevel.LOW, 10), assessed(RiskLevel.SEVERE, 30)])

    assert summary.average_risk == pytest.approx(2.25)


def test_average_risk_excludes_unknown_miles() -> None:
    summary = summarize(
        [assessed(RiskLevel.LOW, 10), assessed(None, 10), assessed(RiskLevel.HIGH, 10)]
    )

    assert summary.average_risk == pytest.approx(1.0)
    assert summary.unknown_mi == pytest.approx(10)


def test_all_unknown_route_has_no_average() -> None:
    summary = summarize([assessed(None, 10), assessed(None, 5)])

    assert summary.average_risk is None
    assert summary.max_level is None
    assert summary.unknown_mi == pytest.approx(15)


def test_risk_segments_are_contiguous_and_cover_route() -> None:
    timeline = constant_speed_timeline(line_along_equator(60, vertices=13), speed_mph=60)
    checkpoints = place_checkpoints(timeline, 25, DEPARTURE_UTC)
    levels = [RiskLevel.LOW, RiskLevel.HIGH, None, RiskLevel.SEVERE]
    items = [assess_checkpoint(c, level) for c, level in zip(checkpoints, levels, strict=True)]

    segments = risk_segments(timeline, items)

    assert [segment.level for segment in segments] == levels
    assert segments[0].start_m == 0
    assert segments[-1].end_m == pytest.approx(timeline.length_m)
    assert all(a.end_m == b.start_m for a, b in pairwise(segments))
    assert all(len(segment.coordinates) >= 2 for segment in segments)
