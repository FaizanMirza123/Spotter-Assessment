from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

import flexpolyline
import httpx

from domain.geo import Coordinate
from domain.routes import RouteCandidate, RouteSource
from domain.timeline import SectionInput, SpanInput, build_timeline
from domain.units import lb_to_kg
from integrations.errors import RouteNotFound, UpstreamBadResponse
from integrations.http import get_json

ROUTES_URL = "https://router.hereapi.com/v8/routes"
PROVIDER = "here"
TRACTOR_TRAILER_TARE_LB = 35_000
MAIN_ALTERNATIVES = 3
MAX_LABELS = 2
LANGUAGE = "en-US"
NO_ROUTE_MESSAGE = "No truck route was found between these points."


@dataclass(frozen=True, slots=True)
class ParsedRoute:
    candidate: RouteCandidate
    has_critical_notice: bool


def gross_weight_kg(load_weight_lb: int) -> int:
    return round(lb_to_kg(load_weight_lb + TRACTOR_TRAILER_TARE_LB))


def format_point(coordinate: Coordinate) -> str:
    return f"{round(coordinate.lat, 6)},{round(coordinate.lng, 6)}"


def _format_departure(departure_utc: datetime) -> str:
    if departure_utc.tzinfo is None or departure_utc.utcoffset() is None:
        raise ValueError("departure time must be timezone-aware")
    return departure_utc.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def _route_params(
    origin: Coordinate,
    destination: Coordinate,
    departure_utc: datetime,
    load_weight_lb: int,
    api_key: str,
) -> dict[str, str]:
    weight_kg = str(gross_weight_kg(load_weight_lb))
    return {
        "transportMode": "truck",
        "origin": format_point(origin),
        "destination": format_point(destination),
        "departureTime": _format_departure(departure_utc),
        "return": "polyline,summary,routeLabels",
        "spans": "length,duration,maxSpeed",
        "vehicle[grossWeight]": weight_kg,
        "vehicle[currentWeight]": weight_kg,
        "lang": LANGUAGE,
        "apiKey": api_key,
    }


def _section_input(section: Mapping[str, Any]) -> SectionInput:
    coordinates = tuple(
        Coordinate(lat=point[0], lng=point[1]) for point in flexpolyline.decode(section["polyline"])
    )
    spans = tuple(
        SpanInput(offset=span["offset"], duration_s=span["duration"]) for span in section["spans"]
    )
    return SectionInput(
        coordinates=coordinates,
        spans=spans,
        departure_utc=datetime.fromisoformat(section["departure"]["time"]),
        arrival_utc=datetime.fromisoformat(section["arrival"]["time"]),
    )


def _parse_route(route: Mapping[str, Any], here_index: int, source: RouteSource) -> ParsedRoute:
    sections = route["sections"]
    labels = tuple(label["name"]["value"] for label in route.get("routeLabels", []))
    candidate = RouteCandidate(
        source=source,
        labels=labels[:MAX_LABELS],
        timeline=build_timeline([_section_input(section) for section in sections]),
        length_m=sum(section["summary"]["length"] for section in sections),
        duration_s=sum(section["summary"]["duration"] for section in sections),
        here_index=here_index,
    )
    has_critical_notice = any(
        notice.get("severity") == "critical"
        for section in sections
        for notice in section.get("notices", [])
    )
    return ParsedRoute(candidate=candidate, has_critical_notice=has_critical_notice)


def _no_route_message(payload: Mapping[str, Any]) -> str:
    notices = payload.get("notices") or []
    return notices[0].get("title", NO_ROUTE_MESSAGE) if notices else NO_ROUTE_MESSAGE


def parse_routes(payload: Mapping[str, Any], source: RouteSource) -> list[ParsedRoute]:
    try:
        routes = payload["routes"]
        if not routes:
            raise RouteNotFound(_no_route_message(payload))
        return [_parse_route(route, index, source) for index, route in enumerate(routes)]
    except (KeyError, TypeError, ValueError, IndexError) as exc:
        raise UpstreamBadResponse(PROVIDER, "unexpected routing response") from exc


def fetch_truck_routes(
    origin: Coordinate,
    destination: Coordinate,
    departure_utc: datetime,
    load_weight_lb: int,
    client: httpx.Client,
    api_key: str,
) -> list[ParsedRoute]:
    params = _route_params(origin, destination, departure_utc, load_weight_lb, api_key)
    params["alternatives"] = str(MAIN_ALTERNATIVES)
    payload = get_json(client, ROUTES_URL, params=params, provider=PROVIDER)
    return parse_routes(payload, source="here")


def fetch_detour_route(
    origin: Coordinate,
    destination: Coordinate,
    via: Coordinate,
    departure_utc: datetime,
    load_weight_lb: int,
    client: httpx.Client,
    api_key: str,
) -> ParsedRoute | None:
    params = _route_params(origin, destination, departure_utc, load_weight_lb, api_key)
    params["alternatives"] = "0"
    params["via"] = f"{format_point(via)}!passThrough=true"
    payload = get_json(client, ROUTES_URL, params=params, provider=PROVIDER)
    try:
        return parse_routes(payload, source="detour")[0]
    except RouteNotFound:
        return None


@dataclass(frozen=True, slots=True)
class HereRouting:
    client: httpx.Client
    api_key: str

    def fetch_truck_routes(
        self,
        origin: Coordinate,
        destination: Coordinate,
        departure_utc: datetime,
        load_weight_lb: int,
    ) -> list[ParsedRoute]:
        return fetch_truck_routes(
            origin, destination, departure_utc, load_weight_lb, self.client, self.api_key
        )

    def fetch_detour_route(
        self,
        origin: Coordinate,
        destination: Coordinate,
        via: Coordinate,
        departure_utc: datetime,
        load_weight_lb: int,
    ) -> ParsedRoute | None:
        return fetch_detour_route(
            origin, destination, via, departure_utc, load_weight_lb, self.client, self.api_key
        )
