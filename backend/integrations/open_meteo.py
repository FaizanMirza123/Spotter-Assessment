from __future__ import annotations

import math
from collections.abc import Iterable, Mapping, Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import datetime
from functools import partial
from typing import Any, Protocol

import httpx

from domain.geo import Coordinate
from domain.weather import WeatherSeries
from integrations.errors import UpstreamBadResponse
from integrations.http import get_json

FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
PROVIDER = "open-meteo"
HOURLY_VARIABLES = "wind_speed_10m,wind_gusts_10m,rain,showers,snowfall"
FORECAST_HOURS = 240
SNAP_STEPS_PER_DEGREE = 10
BATCH_SIZE = 50
MAX_CONCURRENT_REQUESTS = 4
CACHE_TTL_S = 3600
SECONDS_PER_HOUR = 3600


class SeriesCache(Protocol):
    def get(self, key: str) -> Any: ...

    def set(self, key: str, value: Any, timeout: int) -> None: ...


def _snap_value(value: float) -> float:
    return math.floor(value * SNAP_STEPS_PER_DEGREE + 0.5) / SNAP_STEPS_PER_DEGREE


def snap(coordinate: Coordinate) -> Coordinate:
    return Coordinate(lat=_snap_value(coordinate.lat), lng=_snap_value(coordinate.lng))


def _cache_key(coordinate: Coordinate, hour_epoch: int) -> str:
    return f"om:v1:{coordinate.lat:.1f}:{coordinate.lng:.1f}:{hour_epoch}"


def _batch_params(batch: Sequence[Coordinate]) -> dict[str, str]:
    return {
        "latitude": ",".join(f"{coordinate.lat:.1f}" for coordinate in batch),
        "longitude": ",".join(f"{coordinate.lng:.1f}" for coordinate in batch),
        "hourly": HOURLY_VARIABLES,
        "wind_speed_unit": "mph",
        "precipitation_unit": "inch",
        "timezone": "GMT",
        "timeformat": "unixtime",
        "forecast_hours": str(FORECAST_HOURS),
    }


def _sum_or_none(first: float | None, second: float | None) -> float | None:
    return None if first is None or second is None else first + second


def _parse_series(location: Mapping[str, Any]) -> WeatherSeries:
    hourly = location["hourly"]
    return WeatherSeries(
        times_unix=tuple(int(time) for time in hourly["time"]),
        wind_mph=tuple(hourly["wind_speed_10m"]),
        gust_mph=tuple(hourly["wind_gusts_10m"]),
        rain_in_hr=tuple(
            _sum_or_none(rain, showers)
            for rain, showers in zip(hourly["rain"], hourly["showers"], strict=True)
        ),
        snow_in_hr=tuple(hourly["snowfall"]),
    )


def _fetch_batch(client: httpx.Client, batch: Sequence[Coordinate]) -> list[WeatherSeries]:
    payload = get_json(client, FORECAST_URL, params=_batch_params(batch), provider=PROVIDER)
    locations = payload if isinstance(payload, list) else [payload]
    try:
        if len(locations) != len(batch):
            raise ValueError(f"expected {len(batch)} locations, got {len(locations)}")
        return [_parse_series(location) for location in locations]
    except (KeyError, TypeError, ValueError) as exc:
        raise UpstreamBadResponse(PROVIDER, f"unexpected forecast response: {exc}") from exc


def fetch_series(
    coordinates: Iterable[Coordinate],
    now_utc: datetime,
    client: httpx.Client,
    cache: SeriesCache,
) -> dict[Coordinate, WeatherSeries]:
    if now_utc.tzinfo is None or now_utc.utcoffset() is None:
        raise ValueError("now_utc must be timezone-aware")
    hour_epoch = int(now_utc.timestamp()) // SECONDS_PER_HOUR * SECONDS_PER_HOUR
    unique = sorted({snap(coordinate) for coordinate in coordinates}, key=lambda c: (c.lat, c.lng))
    series: dict[Coordinate, WeatherSeries] = {}
    missing: list[Coordinate] = []
    for coordinate in unique:
        cached = cache.get(_cache_key(coordinate, hour_epoch))
        if cached is None:
            missing.append(coordinate)
        else:
            series[coordinate] = cached
    batches = [missing[start : start + BATCH_SIZE] for start in range(0, len(missing), BATCH_SIZE)]
    if not batches:
        return series
    with ThreadPoolExecutor(max_workers=min(MAX_CONCURRENT_REQUESTS, len(batches))) as pool:
        fetched_batches = pool.map(partial(_fetch_batch, client), batches)
        for batch, fetched in zip(batches, fetched_batches, strict=True):
            for coordinate, location_series in zip(batch, fetched, strict=True):
                series[coordinate] = location_series
                cache.set(_cache_key(coordinate, hour_epoch), location_series, timeout=CACHE_TTL_S)
    return series


@dataclass(frozen=True, slots=True)
class OpenMeteoWeather:
    client: httpx.Client
    cache: SeriesCache

    def series_for(
        self, coordinates: Iterable[Coordinate], now_utc: datetime
    ) -> dict[Coordinate, WeatherSeries]:
        requested = list(coordinates)
        by_snapped = fetch_series(requested, now_utc, self.client, self.cache)
        return {coordinate: by_snapped[snap(coordinate)] for coordinate in requested}
