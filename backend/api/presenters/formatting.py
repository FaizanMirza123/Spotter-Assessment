from __future__ import annotations

from datetime import UTC, datetime

from domain.geo import Coordinate
from domain.risk import RiskLevel
from domain.units import meters_to_miles

UNKNOWN_LEVEL = "unknown"
COORDINATE_DECIMALS = 5
MPH_DECIMALS = 1
INCH_DECIMALS = 3


def iso_utc(moment: datetime) -> str:
    return moment.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def miles(meters: float) -> float:
    return round(meters_to_miles(meters), 1)


def lng_lat(coordinate: Coordinate) -> list[float]:
    return [
        round(coordinate.lng, COORDINATE_DECIMALS),
        round(coordinate.lat, COORDINATE_DECIMALS),
    ]


def level_name(level: RiskLevel | None) -> str:
    return UNKNOWN_LEVEL if level is None else level.api_value


def mph(value: float | None) -> float | None:
    return None if value is None else round(value, MPH_DECIMALS)


def inches(value: float | None) -> float | None:
    return None if value is None else round(value, INCH_DECIMALS)
