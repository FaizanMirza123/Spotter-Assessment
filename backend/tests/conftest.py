from __future__ import annotations

from collections.abc import Iterator
from datetime import datetime
from typing import Any

import pytest
import respx
from django.core.cache import cache
from rest_framework.test import APIClient

from tests.fixture_files import load_fixture


@pytest.fixture(autouse=True)
def http_mock() -> Iterator[respx.MockRouter]:
    with respx.mock(assert_all_mocked=True, assert_all_called=False) as router:
        yield router


@pytest.fixture(autouse=True)
def clear_cache() -> None:
    cache.clear()


@pytest.fixture(autouse=True)
def no_retry_delay(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("integrations.http.RETRY_DELAY_S", 0)


@pytest.fixture
def api_client() -> APIClient:
    return APIClient()


@pytest.fixture(scope="session")
def recording() -> dict[str, Any]:
    return load_fixture("recording.json")


@pytest.fixture(scope="session")
def recorded_departure_utc(recording: dict[str, Any]) -> datetime:
    return datetime.fromisoformat(recording["departure_utc"])


@pytest.fixture(scope="session")
def recorded_now_utc(recording: dict[str, Any]) -> datetime:
    return datetime.fromisoformat(recording["weather_recorded_at_utc"])
