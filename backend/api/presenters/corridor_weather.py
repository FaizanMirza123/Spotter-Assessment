from __future__ import annotations

from typing import Any

from api.presenters.formatting import inches, iso_utc, level_name, mph
from services.corridor_weather import CorridorCell, CorridorWeather


def _cell(cell: CorridorCell) -> dict[str, Any]:
    return {
        "lng": cell.coordinate.lng,
        "lat": cell.coordinate.lat,
        "risk": [level_name(level) for level in cell.risk],
        "gust_mph": [mph(value) for value in cell.gust_mph],
        "rain_in_hr": [inches(value) for value in cell.rain_in_hr],
        "snow_in_hr": [inches(value) for value in cell.snow_in_hr],
    }


def present_corridor_weather(result: CorridorWeather) -> dict[str, Any]:
    return {
        "frame_times": [iso_utc(frame) for frame in result.frame_times],
        "cells": [_cell(cell) for cell in result.cells],
    }
