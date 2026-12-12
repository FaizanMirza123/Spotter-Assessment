from __future__ import annotations

from collections.abc import Iterator

import pytest
import respx
from django.core.cache import cache
from rest_framework.test import APIClient


@pytest.fixture(autouse=True)
def http_mock() -> Iterator[respx.MockRouter]:
    with respx.mock(assert_all_mocked=True, assert_all_called=False) as router:
        yield router


@pytest.fixture(autouse=True)
def clear_cache() -> None:
    cache.clear()


@pytest.fixture
def api_client() -> APIClient:
    return APIClient()
