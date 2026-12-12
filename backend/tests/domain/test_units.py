from __future__ import annotations

from datetime import UTC, datetime

import pytest

from domain.units import ceil_to_hour, lb_to_kg


def test_ceil_to_hour_keeps_exact_hour() -> None:
    moment = datetime(2026, 12, 13, 15, 0, 0, tzinfo=UTC)

    assert ceil_to_hour(moment) == moment


@pytest.mark.parametrize(
    ("moment", "expected"),
    [
        (datetime(2026, 12, 13, 15, 0, 1, tzinfo=UTC), datetime(2026, 12, 13, 16, tzinfo=UTC)),
        (datetime(2026, 12, 13, 23, 30, tzinfo=UTC), datetime(2026, 12, 14, 0, tzinfo=UTC)),
    ],
)
def test_ceil_to_hour_rounds_partial_hour_up(moment: datetime, expected: datetime) -> None:
    assert ceil_to_hour(moment) == expected


def test_ceil_to_hour_rejects_naive_datetime() -> None:
    with pytest.raises(ValueError):
        ceil_to_hour(datetime(2026, 12, 13, 15, 0))


def test_lb_to_kg_for_d16_example() -> None:
    assert round(lb_to_kg(42_000 + 35_000)) == 34_927
