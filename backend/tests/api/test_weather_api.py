from __future__ import annotations

from datetime import datetime
from typing import Any

import pytest
import respx
from rest_framework.test import APIClient

from services.corridor_weather import FRAME_COUNT
from tests.fixture_files import load_fixture
from tests.recorded import serve_open_meteo

URL = "/api/weather/corridor"
CORRIDOR_WEATHER = load_fixture("open_meteo/corridor_denver_chicago.json")
CELL_KEYS = {"lng", "lat", "risk", "gust_mph", "rain_in_hr", "snow_in_hr"}


@pytest.fixture(autouse=True)
def frozen_now(monkeypatch: pytest.MonkeyPatch, recorded_now_utc: datetime) -> None:
    monkeypatch.setattr("api.views.weather.timezone.now", lambda: recorded_now_utc)


@pytest.fixture
def payload(recording: dict[str, Any]) -> dict[str, Any]:
    return {
        "departure_time": recording["departure_utc"],
        "load_weight_lb": recording["load_weight_lb"],
        "cell_size_deg": recording["corridor_cell_size_deg"],
        "cells": recording["corridor_cells"],
    }


def _details(response: Any) -> dict[str, Any]:
    error = response.json()["error"]
    assert error["code"] == "validation_error"
    return error["details"]


def test_corridor_matches_contract(
    api_client: APIClient, http_mock: respx.MockRouter, payload: dict[str, Any]
) -> None:
    serve_open_meteo(http_mock, CORRIDOR_WEATHER)

    response = api_client.post(URL, payload, format="json")

    assert response.status_code == 200
    body = response.json()
    assert set(body) == {"frame_times", "cells"}
    assert len(body["frame_times"]) == FRAME_COUNT
    assert body["frame_times"][0] == payload["departure_time"]
    assert [[cell["lng"], cell["lat"]] for cell in body["cells"]] == payload["cells"]
    for cell in body["cells"]:
        assert set(cell) == CELL_KEYS
        for key in ("risk", "gust_mph", "rain_in_hr", "snow_in_hr"):
            assert len(cell[key]) == FRAME_COUNT


def test_corridor_rejects_more_than_250_cells(
    api_client: APIClient, payload: dict[str, Any]
) -> None:
    payload["cells"] = [[-100.0, 40.0]] * 251

    response = api_client.post(URL, payload, format="json")

    assert response.status_code == 400
    assert "cells" in _details(response)


def test_corridor_rejects_unknown_cell_size(api_client: APIClient, payload: dict[str, Any]) -> None:
    payload["cell_size_deg"] = 0.33

    response = api_client.post(URL, payload, format="json")

    assert response.status_code == 400
    assert "cell_size_deg" in _details(response)


def test_corridor_rejects_invalid_coordinates(
    api_client: APIClient, payload: dict[str, Any]
) -> None:
    payload["cells"] = [[200, 10]]

    response = api_client.post(URL, payload, format="json")

    assert response.status_code == 400
    assert "cells" in _details(response)
