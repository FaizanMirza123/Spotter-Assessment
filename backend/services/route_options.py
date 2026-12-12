from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from domain.detours import detour_points, is_acceptable_detour_length
from domain.geo import Coordinate
from domain.routes import RouteCandidate
from domain.similarity import is_duplicate
from integrations.errors import RouteNotFound, UpstreamError, UpstreamRateLimited
from integrations.here_routing import ParsedRoute
from services.providers import RoutingProvider

TARGET_ROUTE_COUNT = 3
SKIPPED_RESTRICTED_NOTICE = "Skipped a HERE route that violates a truck restriction"
ALL_RESTRICTED_MESSAGE = "Every truck route HERE found violates a truck restriction."


@dataclass(frozen=True, slots=True)
class RouteOption:
    id: str
    label: str
    candidate: RouteCandidate


@dataclass(frozen=True, slots=True)
class RouteOptions:
    routes: tuple[RouteOption, ...]
    notices: tuple[str, ...]


def _is_new_distinct(route: ParsedRoute, kept: list[RouteCandidate]) -> bool:
    return not is_duplicate(route.candidate.timeline, [candidate.timeline for candidate in kept])


def _distinct_here_routes(parsed: list[ParsedRoute], notices: list[str]) -> list[RouteCandidate]:
    kept: list[RouteCandidate] = []
    for route in parsed:
        if route.has_critical_notice:
            if SKIPPED_RESTRICTED_NOTICE not in notices:
                notices.append(SKIPPED_RESTRICTED_NOTICE)
        elif len(kept) < TARGET_ROUTE_COUNT and _is_new_distinct(route, kept):
            kept.append(route.candidate)
    return kept


def _add_detours(
    kept: list[RouteCandidate],
    origin: Coordinate,
    destination: Coordinate,
    departure_utc: datetime,
    load_weight_lb: int,
    routing: RoutingProvider,
) -> None:
    primary = kept[0]
    for candidate in detour_points(primary.timeline):
        if len(kept) >= TARGET_ROUTE_COUNT:
            return
        try:
            detour = routing.fetch_detour_route(
                origin, destination, candidate.via, departure_utc, load_weight_lb
            )
        except UpstreamRateLimited:
            return
        except UpstreamError:
            continue
        if (
            detour is not None
            and not detour.has_critical_notice
            and is_acceptable_detour_length(detour.candidate.length_m, primary.length_m)
            and _is_new_distinct(detour, kept)
        ):
            kept.append(detour.candidate)


def _label(candidate: RouteCandidate, number: int, used: set[str]) -> str:
    label = f"Via {' / '.join(candidate.labels)}" if candidate.labels else f"Route {number}"
    return f"{label} (Route {number})" if label in used else label


def _options(kept: list[RouteCandidate]) -> tuple[RouteOption, ...]:
    options: list[RouteOption] = []
    used: set[str] = set()
    for number, candidate in enumerate(kept, start=1):
        label = _label(candidate, number, used)
        used.add(label)
        options.append(RouteOption(id=f"route-{number}", label=label, candidate=candidate))
    return tuple(options)


def _shortfall_notice(count: int) -> str:
    if count == 1:
        return "Only 1 distinct truck route was found between these points."
    return f"Only {count} distinct truck routes were found between these points."


def get_route_options(
    origin: Coordinate,
    destination: Coordinate,
    departure_utc: datetime,
    load_weight_lb: int,
    routing: RoutingProvider,
) -> RouteOptions:
    notices: list[str] = []
    parsed = routing.fetch_truck_routes(origin, destination, departure_utc, load_weight_lb)
    kept = _distinct_here_routes(parsed, notices)
    if not kept:
        raise RouteNotFound(ALL_RESTRICTED_MESSAGE)
    if len(kept) < TARGET_ROUTE_COUNT:
        _add_detours(kept, origin, destination, departure_utc, load_weight_lb, routing)
    if len(kept) < TARGET_ROUTE_COUNT:
        notices.append(_shortfall_notice(len(kept)))
    return RouteOptions(routes=_options(kept), notices=tuple(notices))
