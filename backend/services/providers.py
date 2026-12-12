from __future__ import annotations

from collections.abc import Iterable
from datetime import datetime
from typing import Protocol

from domain.geo import Coordinate
from domain.weather import WeatherSeries
from integrations.here_routing import ParsedRoute


class RoutingProvider(Protocol):
    def fetch_truck_routes(
        self,
        origin: Coordinate,
        destination: Coordinate,
        departure_utc: datetime,
        load_weight_lb: int,
    ) -> list[ParsedRoute]: ...

    def fetch_detour_route(
        self,
        origin: Coordinate,
        destination: Coordinate,
        via: Coordinate,
        departure_utc: datetime,
        load_weight_lb: int,
    ) -> ParsedRoute | None: ...


class WeatherProvider(Protocol):
    def series_for(
        self, coordinates: Iterable[Coordinate], now_utc: datetime
    ) -> dict[Coordinate, WeatherSeries]: ...
