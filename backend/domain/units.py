from __future__ import annotations

from datetime import UTC, datetime, timedelta

METERS_PER_MILE = 1609.344
LB_PER_KG = 2.20462262


def meters_to_miles(meters: float) -> float:
    return meters / METERS_PER_MILE


def miles_to_meters(miles: float) -> float:
    return miles * METERS_PER_MILE


def lb_to_kg(pounds: float) -> float:
    return pounds / LB_PER_KG


def ceil_to_hour(moment: datetime) -> datetime:
    if moment.tzinfo is None or moment.utcoffset() is None:
        raise ValueError("ceil_to_hour requires a timezone-aware datetime")
    moment_utc = moment.astimezone(UTC)
    floored = moment_utc.replace(minute=0, second=0, microsecond=0)
    return floored if floored == moment_utc else floored + timedelta(hours=1)
