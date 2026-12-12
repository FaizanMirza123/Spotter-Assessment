from __future__ import annotations

from collections.abc import Sequence
from datetime import timedelta

import pytest

from domain.checkpoints import Checkpoint, place_checkpoints
from domain.timeline import RouteTimeline
from domain.units import meters_to_miles, miles_to_meters
from tests.builders import DEPARTURE_UTC, constant_speed_timeline, line_along_equator


def _place(
    length_mi: float, interval_mi: float, vertices: int = 2
) -> tuple[RouteTimeline, tuple[Checkpoint, ...]]:
    timeline = constant_speed_timeline(line_along_equator(length_mi, vertices), speed_mph=60)
    return timeline, place_checkpoints(timeline, interval_mi, DEPARTURE_UTC)


def _distances_mi(checkpoints: Sequence[Checkpoint]) -> list[float]:
    return [meters_to_miles(checkpoint.distance_m) for checkpoint in checkpoints]


def _owned_bounds_mi(checkpoints: Sequence[Checkpoint]) -> list[float]:
    return [
        meters_to_miles(bound)
        for checkpoint in checkpoints
        for bound in (checkpoint.owned_start_m, checkpoint.owned_end_m)
    ]


def test_checkpoints_at_interval_plus_destination() -> None:
    _, checkpoints = _place(60, 25)

    assert _distances_mi(checkpoints) == pytest.approx([0, 25, 50, 60], abs=1e-6)
    assert _owned_bounds_mi(checkpoints) == pytest.approx(
        [0, 12.5, 12.5, 37.5, 37.5, 55, 55, 60], abs=1e-6
    )


def test_destination_within_tenth_mile_not_duplicated() -> None:
    _, checkpoints = _place(50.05, 25)

    assert _distances_mi(checkpoints) == pytest.approx([0, 25, 50], abs=1e-6)
    assert meters_to_miles(checkpoints[-1].owned_end_m) == pytest.approx(50.05, abs=1e-6)


def test_route_shorter_than_interval() -> None:
    _, checkpoints = _place(7, 10)

    assert _distances_mi(checkpoints) == pytest.approx([0, 7], abs=1e-6)
    assert _owned_bounds_mi(checkpoints) == pytest.approx([0, 3.5, 3.5, 7], abs=1e-6)


@pytest.mark.parametrize("interval_mi", [10, 25, 50])
def test_owned_miles_sum_to_route_length(interval_mi: int) -> None:
    timeline, checkpoints = _place(123.4, interval_mi, vertices=7)

    assert sum(checkpoint.owned_m for checkpoint in checkpoints) == pytest.approx(
        timeline.length_m, abs=1e-6
    )
    assert timeline.length_m == pytest.approx(miles_to_meters(123.4), abs=1e-6)


def test_eta_equals_departure_plus_drive_time() -> None:
    _, checkpoints = _place(60, 25)

    drift = checkpoints[1].eta_utc - (DEPARTURE_UTC + timedelta(minutes=25))

    assert abs(drift.total_seconds()) < 1e-6
