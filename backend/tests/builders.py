from __future__ import annotations

from datetime import UTC, datetime

from domain.weather import WeatherReading

DEPARTURE_UTC = datetime(2026, 12, 13, 15, 0, tzinfo=UTC)


def reading(
    gust: float | None = None,
    wind: float | None = None,
    rain: float | None = None,
    snow: float | None = None,
    at: datetime = DEPARTURE_UTC,
) -> WeatherReading:
    return WeatherReading(
        time_utc=at, wind_mph=wind, gust_mph=gust, rain_in_hr=rain, snow_in_hr=snow
    )
