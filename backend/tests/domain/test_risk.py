from __future__ import annotations

from collections.abc import Callable

import pytest

from domain.risk import (
    LOAD_RULE_HIGH_WIND,
    LOAD_RULE_SEVERE_WIND,
    RiskLevel,
    apply_load_rules,
    assess_reading,
    classify_rain,
    classify_snow,
    classify_wind,
)
from tests.builders import reading

LOW = RiskLevel.LOW
MODERATE = RiskLevel.MODERATE
HIGH = RiskLevel.HIGH
SEVERE = RiskLevel.SEVERE
NO_TRAVEL = RiskLevel.NO_TRAVEL


@pytest.mark.parametrize(
    ("gust_mph", "expected"),
    [
        (24.99, LOW),
        (25, MODERATE),
        (34.99, MODERATE),
        (35, HIGH),
        (44.99, HIGH),
        (45, SEVERE),
        (54.99, SEVERE),
        (55, NO_TRAVEL),
    ],
)
def test_classify_wind_boundaries(gust_mph: float, expected: RiskLevel) -> None:
    assert classify_wind(gust_mph) is expected


@pytest.mark.parametrize(
    ("rain_in_hr", "expected"),
    [
        (0.0999, LOW),
        (0.10, MODERATE),
        (0.25, HIGH),
        (0.50, SEVERE),
        (1.00, SEVERE),
        (1.0001, NO_TRAVEL),
    ],
)
def test_classify_rain_boundaries(rain_in_hr: float, expected: RiskLevel) -> None:
    assert classify_rain(rain_in_hr) is expected


@pytest.mark.parametrize(
    ("snow_in_hr", "expected"),
    [
        (0.49, LOW),
        (0.5, MODERATE),
        (1.0, HIGH),
        (2.0, SEVERE),
        (3.0, SEVERE),
        (3.01, NO_TRAVEL),
    ],
)
def test_classify_snow_boundaries(snow_in_hr: float, expected: RiskLevel) -> None:
    assert classify_snow(snow_in_hr) is expected


@pytest.mark.parametrize("classify", [classify_wind, classify_rain, classify_snow])
def test_classify_missing_value_returns_none(
    classify: Callable[[float | None], RiskLevel | None],
) -> None:
    assert classify(None) is None


@pytest.mark.parametrize(
    ("gust_mph", "load_weight_lb", "expected_level", "expected_rule"),
    [
        (50, 30_000, SEVERE, None),
        (50, 30_001, NO_TRAVEL, LOAD_RULE_SEVERE_WIND),
        (40, 40_000, HIGH, None),
        (40, 40_001, SEVERE, LOAD_RULE_HIGH_WIND),
        (30, 80_000, MODERATE, None),
        (60, 0, NO_TRAVEL, None),
    ],
)
def test_apply_load_rules(
    gust_mph: float,
    load_weight_lb: int,
    expected_level: RiskLevel,
    expected_rule: str | None,
) -> None:
    base_level = classify_wind(gust_mph)
    assert base_level is not None

    assert apply_load_rules(base_level, load_weight_lb) == (expected_level, expected_rule)


def test_assess_reading_takes_worst_variable() -> None:
    assessment = assess_reading(reading(gust=30, rain=0.30, snow=0.0), load_weight_lb=0)

    assert assessment.level is HIGH
    assert assessment.drivers == ("rain",)


def test_assess_reading_lists_every_tied_driver() -> None:
    assessment = assess_reading(reading(gust=40, rain=0.30, snow=0.0), load_weight_lb=0)

    assert assessment.level is HIGH
    assert assessment.drivers == ("wind", "rain")


def test_assess_reading_low_has_no_drivers() -> None:
    assessment = assess_reading(reading(gust=10, rain=0.0, snow=0.0), load_weight_lb=0)

    assert assessment.level is LOW
    assert assessment.drivers == ()


def test_assess_reading_uses_sustained_wind_when_gust_missing() -> None:
    assessment = assess_reading(reading(gust=None, wind=36), load_weight_lb=0)

    assert assessment.wind_level is HIGH
    assert assessment.wind_metric == "sustained"


def test_assess_reading_ignores_missing_variables() -> None:
    assessment = assess_reading(reading(gust=10, rain=None, snow=1.2), load_weight_lb=0)

    assert assessment.level is HIGH
    assert assessment.rain_level is None


def test_assess_reading_all_missing_is_unknown() -> None:
    assessment = assess_reading(reading(), load_weight_lb=0)

    assert assessment.level is None
    assert assessment.drivers == ()


def test_assess_reading_applies_load_rule() -> None:
    assessment = assess_reading(reading(gust=50, rain=0.0, snow=0.0), load_weight_lb=35_000)

    assert assessment.level is NO_TRAVEL
    assert assessment.load_rule_applied == LOAD_RULE_SEVERE_WIND
    assert assessment.drivers == ("wind",)
