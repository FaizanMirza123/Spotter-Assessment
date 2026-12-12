from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime

from domain.units import ceil_to_hour

SECONDS_PER_HOUR = 3600


@dataclass(frozen=True, slots=True)
class WeatherReading:
    time_utc: datetime
    wind_mph: float | None
    gust_mph: float | None
    rain_in_hr: float | None
    snow_in_hr: float | None


@dataclass(frozen=True, slots=True)
class WeatherSeries:
    times_unix: tuple[int, ...]
    wind_mph: tuple[float | None, ...]
    gust_mph: tuple[float | None, ...]
    rain_in_hr: tuple[float | None, ...]
    snow_in_hr: tuple[float | None, ...]


def reading_at(series: WeatherSeries, moment: datetime) -> WeatherReading | None:
    if not series.times_unix:
        return None
    # D-06: values are preceding-hour aggregates, so the step ending at/after `moment` covers it.
    target_unix = int(ceil_to_hour(moment).timestamp())
    index = (target_unix - series.times_unix[0]) // SECONDS_PER_HOUR
    if not 0 <= index < len(series.times_unix) or series.times_unix[index] != target_unix:
        return None
    return WeatherReading(
        time_utc=datetime.fromtimestamp(target_unix, tz=UTC),
        wind_mph=series.wind_mph[index],
        gust_mph=series.gust_mph[index],
        rain_in_hr=series.rain_in_hr[index],
        snow_in_hr=series.snow_in_hr[index],
    )
