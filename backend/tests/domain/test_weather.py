from __future__ import annotations

from datetime import UTC, datetime

from domain.weather import WeatherSeries, reading_at

FIRST_HOUR = datetime(2026, 12, 13, 15, 0, tzinfo=UTC)
FIRST_HOUR_UNIX = int(FIRST_HOUR.timestamp())
SERIES = WeatherSeries(
    times_unix=tuple(FIRST_HOUR_UNIX + hour * 3600 for hour in range(3)),
    wind_mph=(10.0, 11.0, 12.0),
    gust_mph=(20.0, 21.0, 22.0),
    rain_in_hr=(0.0, 0.1, 0.2),
    snow_in_hr=(0.0, 0.0, 0.5),
)


def test_reading_at_exact_hour_uses_that_step() -> None:
    reading = reading_at(SERIES, datetime(2026, 12, 13, 16, 0, tzinfo=UTC))

    assert reading is not None
    assert reading.gust_mph == 21.0
    assert reading.time_utc == datetime(2026, 12, 13, 16, 0, tzinfo=UTC)


def test_reading_at_mid_hour_uses_following_step() -> None:
    reading = reading_at(SERIES, datetime(2026, 12, 13, 16, 30, tzinfo=UTC))

    assert reading is not None
    assert reading.gust_mph == 22.0
    assert reading.snow_in_hr == 0.5


def test_reading_before_series_is_none() -> None:
    assert reading_at(SERIES, datetime(2026, 12, 13, 13, 59, tzinfo=UTC)) is None


def test_reading_after_series_is_none() -> None:
    assert reading_at(SERIES, datetime(2026, 12, 13, 17, 1, tzinfo=UTC)) is None
