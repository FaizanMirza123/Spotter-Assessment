from __future__ import annotations

import copy
from collections.abc import Iterator
from typing import Any

import httpx
import pytest
import respx

from domain.geo import Coordinate
from integrations.errors import UpstreamRateLimited
from integrations.here_geocoding import AUTOSUGGEST_URL, suggest_places
from integrations.http import create_client
from tests.fixture_files import load_fixture, recorded_response

API_KEY = "test-here-key"


@pytest.fixture
def client() -> Iterator[httpx.Client]:
    with create_client() as http_client:
        yield http_client


@pytest.fixture
def record() -> dict[str, Any]:
    return load_fixture("here/autosuggest_denver.json")


def test_suggest_sends_documented_params(
    http_mock: respx.MockRouter, client: httpx.Client, record: dict[str, Any]
) -> None:
    route = http_mock.get(AUTOSUGGEST_URL).mock(return_value=recorded_response(record))

    suggest_places("Denver", client, API_KEY)

    assert dict(route.calls.last.request.url.params) == {
        "q": "Denver",
        "at": "39.8283,-98.5795",
        "in": "countryCode:USA,CAN",
        "limit": "6",
        "lang": "en-US",
        "apiKey": API_KEY,
    }


def test_suggest_maps_recorded_items(
    http_mock: respx.MockRouter, client: httpx.Client, record: dict[str, Any]
) -> None:
    http_mock.get(AUTOSUGGEST_URL).mock(return_value=recorded_response(record))
    expected = [item for item in record["body"]["items"] if "position" in item]

    suggestions = suggest_places("Denver", client, API_KEY)

    assert [s.id for s in suggestions] == [item["id"] for item in expected]
    assert [s.label for s in suggestions] == [item["address"]["label"] for item in expected]
    assert [s.coordinate for s in suggestions] == [
        Coordinate(lat=item["position"]["lat"], lng=item["position"]["lng"]) for item in expected
    ]


def test_suggest_skips_item_without_position(
    http_mock: respx.MockRouter, client: httpx.Client, record: dict[str, Any]
) -> None:
    without_position = copy.deepcopy(record)
    removed_item = without_position["body"]["items"][0]
    del removed_item["position"]
    http_mock.get(AUTOSUGGEST_URL).mock(return_value=recorded_response(without_position))

    suggestions = suggest_places("Denver", client, API_KEY)

    assert removed_item["id"] not in [s.id for s in suggestions]
    assert len(suggestions) == len(record["body"]["items"]) - 1


def test_suggest_propagates_rate_limit(http_mock: respx.MockRouter, client: httpx.Client) -> None:
    http_mock.get(AUTOSUGGEST_URL).mock(return_value=httpx.Response(429))

    with pytest.raises(UpstreamRateLimited):
        suggest_places("Denver", client, API_KEY)
