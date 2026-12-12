from __future__ import annotations

import argparse
import json
import logging
import os
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from typing import Any

import django
import httpx
from django.core.cache import cache

from domain.detours import detour_points
from domain.geo import Coordinate
from integrations.errors import RouteNotFound, UpstreamError
from integrations.here_geocoding import suggest_places
from integrations.here_routing import fetch_detour_route, fetch_truck_routes
from integrations.http import create_client
from integrations.open_meteo import OpenMeteoWeather, fetch_series
from scripts.fixture_recorder import (
    FIXTURES_DIR,
    ExchangeRecorder,
    FixtureWriter,
    open_meteo_map,
    recording_client,
)
from services.corridor_weather import CorridorRequest, corridor_weather
from services.trip_planner import TripRequest, plan_trip
from tests.recorded import FakeRouting, parsed_recorded_detours, parsed_recorded_routes

logger = logging.getLogger(__name__)

RECORDING_FILE = "recording.json"
ORIGIN = Coordinate(lat=39.7392, lng=-104.9903)
DESTINATION = Coordinate(lat=41.8781, lng=-87.6298)
NO_MATCH_ORIGIN = Coordinate(lat=30.0, lng=-140.0)
LOAD_WEIGHT_LB = 42_000
TRIP_INTERVAL_MI = 25
CORRIDOR_FIXTURE_CELLS = 50
FORECAST_FIXTURES = {
    "forecast_two_locations": (Coordinate(39.7, -105.0), Coordinate(41.9, -87.6)),
    "forecast_single_location": (Coordinate(39.7, -105.0),),
}


class Session:
    def __init__(self, api_key: str) -> None:
        self.api_key = api_key
        self.recorder = ExchangeRecorder()
        self.client: httpx.Client = recording_client(self.recorder, create_client())
        self.writer = FixtureWriter(secret=api_key)

    def last_exchange(self) -> dict[str, Any]:
        return self.recorder.take()[-1]


def _timestamp(moment: datetime) -> str:
    return moment.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def _update_recording(session: Session, **fields: Any) -> None:
    path = FIXTURES_DIR / RECORDING_FILE
    recording = json.loads(path.read_text("utf-8")) if path.exists() else {}
    session.writer.write(RECORDING_FILE, {**recording, **fields})


def record_autosuggest(session: Session) -> None:
    suggest_places("Denver", session.client, session.api_key)
    session.writer.write("here/autosuggest_denver.json", session.last_exchange())


def record_routes(session: Session) -> None:
    now = datetime.now(UTC)
    departure = (now + timedelta(days=1)).replace(hour=15, minute=0, second=0, microsecond=0)
    routes = fetch_truck_routes(
        ORIGIN, DESTINATION, departure, LOAD_WEIGHT_LB, session.client, session.api_key
    )
    session.writer.write("here/routes_denver_chicago.json", session.last_exchange())

    detours = []
    for candidate in detour_points(routes[0].candidate.timeline):
        try:
            fetch_detour_route(
                ORIGIN,
                DESTINATION,
                candidate.via,
                departure,
                LOAD_WEIGHT_LB,
                session.client,
                session.api_key,
            )
        except UpstreamError as exc:
            logger.warning("detour %s/%s failed: %s", candidate.fraction, candidate.side, exc)
        detours.append(
            {
                "fraction": candidate.fraction,
                "side": candidate.side,
                "via": {"lat": candidate.via.lat, "lng": candidate.via.lng},
                "record": session.last_exchange(),
            }
        )
    session.writer.write("here/detours_denver_chicago.json", detours)

    try:
        fetch_truck_routes(
            NO_MATCH_ORIGIN, DESTINATION, departure, LOAD_WEIGHT_LB, session.client, session.api_key
        )
    except RouteNotFound:
        session.writer.write("here/routes_no_match.json", session.last_exchange())
    except UpstreamError as exc:
        raise SystemExit(f"HERE answered the no-match call with an HTTP error: {exc}") from exc
    else:
        raise SystemExit("HERE unexpectedly found a route from the Pacific Ocean origin")

    _update_recording(
        session,
        routes_recorded_at_utc=_timestamp(now),
        departure_utc=_timestamp(departure),
        origin={"lat": ORIGIN.lat, "lng": ORIGIN.lng},
        destination={"lat": DESTINATION.lat, "lng": DESTINATION.lng},
        load_weight_lb=LOAD_WEIGHT_LB,
    )


def record_forecast(session: Session) -> None:
    now = datetime.now(UTC)
    for name, coordinates in FORECAST_FIXTURES.items():
        cache.clear()
        fetch_series(coordinates, now, session.client, cache)
        forecast_map = open_meteo_map(session.recorder.take())
        session.writer.write(f"open_meteo/{name}.json", forecast_map, compact=True)


def _recorded_trip_request() -> TripRequest:
    recording = json.loads((FIXTURES_DIR / RECORDING_FILE).read_text("utf-8"))
    return TripRequest(
        origin=ORIGIN,
        destination=DESTINATION,
        departure_utc=datetime.fromisoformat(recording["departure_utc"]),
        load_weight_lb=LOAD_WEIGHT_LB,
        checkpoint_interval_mi=TRIP_INTERVAL_MI,
    )


def record_trip(session: Session) -> None:
    now = datetime.now(UTC)
    request = _recorded_trip_request()
    routing = FakeRouting(main=parsed_recorded_routes(), detours=parsed_recorded_detours())
    weather = OpenMeteoWeather(client=session.client, cache=cache)
    cache.clear()
    plan = plan_trip(request, now, routing, weather)
    trip_map = open_meteo_map(session.recorder.take())
    session.writer.write("open_meteo/trip_denver_chicago.json", trip_map, compact=True)

    cache.clear()
    corridor_cells = plan.corridor.centers[:CORRIDOR_FIXTURE_CELLS]
    corridor_request = CorridorRequest(
        departure_utc=request.departure_utc,
        load_weight_lb=request.load_weight_lb,
        cells=corridor_cells,
    )
    corridor_weather(corridor_request, now, weather)
    corridor_map = open_meteo_map(session.recorder.take())
    session.writer.write("open_meteo/corridor_denver_chicago.json", corridor_map, compact=True)

    _update_recording(
        session,
        weather_recorded_at_utc=_timestamp(now),
        corridor_cell_size_deg=plan.corridor.cell_size_deg,
        corridor_cells=[[cell.lng, cell.lat] for cell in corridor_cells],
    )


SUBCOMMANDS: dict[str, Callable[[Session], None]] = {
    "autosuggest": record_autosuggest,
    "routes": record_routes,
    "forecast": record_forecast,
    "trip": record_trip,
}


def main() -> None:
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
    django.setup()
    from django.conf import settings

    parser = argparse.ArgumentParser(description="Record real API responses as test fixtures.")
    parser.add_argument("subcommand", choices=[*SUBCOMMANDS, "all"])
    subcommand = parser.parse_args().subcommand

    if not settings.HERE_API_KEY:
        raise SystemExit("HERE_API_KEY is not set in backend/.env")
    session = Session(api_key=settings.HERE_API_KEY)
    selected = SUBCOMMANDS.values() if subcommand == "all" else [SUBCOMMANDS[subcommand]]
    try:
        for record in selected:
            record(session)
    finally:
        session.client.close()
        session.writer.assert_no_secret()
    logger.info(
        "recorded %d fixture file(s), no API key found in them", len(session.writer.written)
    )


if __name__ == "__main__":
    main()
