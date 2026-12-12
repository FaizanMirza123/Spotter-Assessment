from __future__ import annotations

import copy
from dataclasses import dataclass, field
from datetime import datetime
from functools import cache
from typing import Any

import httpx
import respx

from domain.geo import Coordinate
from integrations.here_routing import ROUTES_URL, ParsedRoute, parse_routes
from integrations.open_meteo import FORECAST_URL
from tests.fixture_files import load_fixture

MAIN_FIXTURE = "here/routes_denver_chicago.json"
DETOURS_FIXTURE = "here/detours_denver_chicago.json"


def serve_here(router: respx.MockRouter) -> respx.Route:
    def respond(request: httpx.Request) -> httpx.Response:
        via = request.url.params.get("via")
        if via is None:
            record = load_fixture(MAIN_FIXTURE)
        else:
            matches = [
                d["record"]
                for d in _detour_records()
                if d["record"]["request"]["params"]["via"] == via
            ]
            if not matches:
                raise AssertionError(f"no recorded HERE detour for via={via}")
            record = matches[0]
        return httpx.Response(record["status_code"], json=record["body"])

    return router.get(ROUTES_URL).mock(side_effect=respond)


def serve_open_meteo(router: respx.MockRouter, mapping: dict[str, Any]) -> respx.Route:
    def respond(request: httpx.Request) -> httpx.Response:
        key = f"{request.url.params['latitude']}|{request.url.params['longitude']}"
        if key not in mapping:
            raise AssertionError(f"no recorded Open-Meteo response for {key}")
        return httpx.Response(mapping[key]["status_code"], json=mapping[key]["body"])

    return router.get(FORECAST_URL).mock(side_effect=respond)


@cache
def _main_body() -> dict[str, Any]:
    return load_fixture(MAIN_FIXTURE)["body"]


@cache
def _detour_records() -> tuple[dict[str, Any], ...]:
    return tuple(load_fixture(DETOURS_FIXTURE))


def parsed_recorded_routes() -> list[ParsedRoute]:
    return parse_routes(_main_body(), source="here")


def parsed_recorded_detours() -> list[ParsedRoute | None]:
    return [
        parse_routes(record["record"]["body"], source="detour")[0]
        if record["record"]["body"].get("routes")
        else None
        for record in _detour_records()
    ]


def recorded_main_body() -> dict[str, Any]:
    return copy.deepcopy(_main_body())


def recorded_detour_body(index: int) -> dict[str, Any]:
    return copy.deepcopy(_detour_records()[index]["record"]["body"])


@dataclass
class FakeRouting:
    main: list[ParsedRoute]
    detours: list[ParsedRoute | None] = field(default_factory=list)
    calls: list[tuple[str, Coordinate | None]] = field(default_factory=list)

    def fetch_truck_routes(
        self,
        origin: Coordinate,
        destination: Coordinate,
        departure_utc: datetime,
        load_weight_lb: int,
    ) -> list[ParsedRoute]:
        self.calls.append(("main", None))
        return list(self.main)

    def fetch_detour_route(
        self,
        origin: Coordinate,
        destination: Coordinate,
        via: Coordinate,
        departure_utc: datetime,
        load_weight_lb: int,
    ) -> ParsedRoute | None:
        detour_index = sum(1 for kind, _ in self.calls if kind == "detour")
        self.calls.append(("detour", via))
        return self.detours[detour_index] if detour_index < len(self.detours) else None

    @property
    def detour_vias(self) -> list[Coordinate]:
        return [via for kind, via in self.calls if kind == "detour" and via is not None]
