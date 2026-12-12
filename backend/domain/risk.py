from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from enum import IntEnum
from typing import Literal

from domain.weather import WeatherReading

WindMetric = Literal["gust", "sustained"]
RiskVariable = Literal["wind", "rain", "snow"]

LOAD_RULE_SEVERE_WIND = "wind_45_54_over_30000_lb"
LOAD_RULE_HIGH_WIND = "wind_35_44_over_40000_lb"
SEVERE_WIND_LOAD_LIMIT_LB = 30_000
HIGH_WIND_LOAD_LIMIT_LB = 40_000


class RiskLevel(IntEnum):
    LOW = 0
    MODERATE = 1
    HIGH = 2
    SEVERE = 3
    NO_TRAVEL = 4

    @property
    def api_value(self) -> str:
        return self.name.lower()


@dataclass(frozen=True, slots=True)
class UpperBound:
    limit: float
    inclusive: bool = False

    def contains(self, value: float) -> bool:
        return value < self.limit or (self.inclusive and value == self.limit)


WIND_BOUNDS_MPH = (UpperBound(25), UpperBound(35), UpperBound(45), UpperBound(55))
RAIN_BOUNDS_IN_HR = (
    UpperBound(0.10),
    UpperBound(0.25),
    UpperBound(0.50),
    # D-07: the table's "> 1.00" makes exactly 1.00 in/hr Severe.
    UpperBound(1.00, inclusive=True),
)
SNOW_BOUNDS_IN_HR = (
    UpperBound(0.5),
    UpperBound(1.0),
    UpperBound(2.0),
    # D-07: the table's "> 3.0" makes exactly 3.0 in/hr Severe.
    UpperBound(3.0, inclusive=True),
)


@dataclass(frozen=True, slots=True)
class RiskAssessment:
    level: RiskLevel | None
    wind_level: RiskLevel | None
    rain_level: RiskLevel | None
    snow_level: RiskLevel | None
    wind_metric: WindMetric | None
    load_rule_applied: str | None
    drivers: tuple[RiskVariable, ...]


def _classify(value: float | None, bounds: Sequence[UpperBound]) -> RiskLevel | None:
    if value is None:
        return None
    for level, bound in zip(RiskLevel, bounds, strict=False):
        if bound.contains(value):
            return level
    return RiskLevel.NO_TRAVEL


def classify_wind(speed_mph: float | None) -> RiskLevel | None:
    return _classify(speed_mph, WIND_BOUNDS_MPH)


def classify_rain(rate_in_hr: float | None) -> RiskLevel | None:
    return _classify(rate_in_hr, RAIN_BOUNDS_IN_HR)


def classify_snow(rate_in_hr: float | None) -> RiskLevel | None:
    return _classify(rate_in_hr, SNOW_BOUNDS_IN_HR)


def apply_load_rules(wind_level: RiskLevel, load_weight_lb: int) -> tuple[RiskLevel, str | None]:
    if wind_level is RiskLevel.SEVERE and load_weight_lb > SEVERE_WIND_LOAD_LIMIT_LB:
        return RiskLevel.NO_TRAVEL, LOAD_RULE_SEVERE_WIND
    if wind_level is RiskLevel.HIGH and load_weight_lb > HIGH_WIND_LOAD_LIMIT_LB:
        return RiskLevel.SEVERE, LOAD_RULE_HIGH_WIND
    return wind_level, None


def _wind_value(reading: WeatherReading) -> tuple[float | None, WindMetric | None]:
    if reading.gust_mph is not None:
        return reading.gust_mph, "gust"
    if reading.wind_mph is not None:
        return reading.wind_mph, "sustained"
    return None, None


def assess_reading(reading: WeatherReading, load_weight_lb: int) -> RiskAssessment:
    wind_value, wind_metric = _wind_value(reading)
    base_wind_level = classify_wind(wind_value)
    wind_level, load_rule = (
        (None, None)
        if base_wind_level is None
        else apply_load_rules(base_wind_level, load_weight_lb)
    )
    by_variable: dict[RiskVariable, RiskLevel | None] = {
        "wind": wind_level,
        "rain": classify_rain(reading.rain_in_hr),
        "snow": classify_snow(reading.snow_in_hr),
    }
    known_levels = [level for level in by_variable.values() if level is not None]
    level = max(known_levels) if known_levels else None
    drivers = (
        tuple(name for name, variable_level in by_variable.items() if variable_level == level)
        if level is not None and level >= RiskLevel.MODERATE
        else ()
    )
    return RiskAssessment(
        level=level,
        wind_level=wind_level,
        rain_level=by_variable["rain"],
        snow_level=by_variable["snow"],
        wind_metric=wind_metric,
        load_rule_applied=load_rule,
        drivers=drivers,
    )
