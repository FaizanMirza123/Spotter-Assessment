from __future__ import annotations

from datetime import datetime

import pytest

from domain.detours import detour_points
from domain.geo import Coordinate
from integrations.errors import RouteNotFound
from integrations.here_routing import ParsedRoute, parse_routes
from services.route_options import (
    SKIPPED_RESTRICTED_NOTICE,
    RouteOptions,
    get_route_options,
)
from tests.recorded import (
    FakeRouting,
    parsed_recorded_detours,
    parsed_recorded_routes,
    recorded_detour_body,
    recorded_main_body,
)

ORIGIN = Coordinate(lat=39.7392, lng=-104.9903)
DESTINATION = Coordinate(lat=41.8781, lng=-87.6298)
LOAD_WEIGHT_LB = 42_000


def _options(routing: FakeRouting, departure: datetime) -> RouteOptions:
    return get_route_options(ORIGIN, DESTINATION, departure, LOAD_WEIGHT_LB, routing)


def _main_with_critical_notice(route_index: int) -> list[ParsedRoute]:
    body = recorded_main_body()
    body["routes"][route_index]["sections"][0].setdefault("notices", []).append(
        {"code": "violatedVehicleRestriction", "severity": "critical", "title": "Restricted"}
    )
    return parse_routes(body, source="here")


def test_three_distinct_routes_need_no_detours(recorded_departure_utc: datetime) -> None:
    routing = FakeRouting(main=parsed_recorded_routes(), detours=parsed_recorded_detours())

    options = _options(routing, recorded_departure_utc)

    assert len(options.routes) == 3
    assert routing.detour_vias == []
    assert options.notices == ()


def test_duplicate_alternative_is_removed(recorded_departure_utc: datetime) -> None:
    first = parsed_recorded_routes()[0]
    routing = FakeRouting(main=[first, first])

    options = _options(routing, recorded_departure_utc)

    assert [option.candidate for option in options.routes] == [first.candidate]


def test_critical_route_is_skipped_with_notice(recorded_departure_utc: datetime) -> None:
    main = _main_with_critical_notice(0)
    routing = FakeRouting(main=main)

    options = _options(routing, recorded_departure_utc)

    assert [option.candidate for option in options.routes] == [r.candidate for r in main[1:]]
    assert SKIPPED_RESTRICTED_NOTICE in options.notices


def test_all_routes_restricted_raises_route_not_found(recorded_departure_utc: datetime) -> None:
    body = recorded_main_body()
    for route in body["routes"]:
        route["sections"][0].setdefault("notices", []).append(
            {"code": "violatedVehicleRestriction", "severity": "critical", "title": "Restricted"}
        )
    routing = FakeRouting(main=parse_routes(body, source="here"))

    with pytest.raises(RouteNotFound):
        _options(routing, recorded_departure_utc)


def test_detours_requested_in_documented_order(recorded_departure_utc: datetime) -> None:
    primary = parsed_recorded_routes()[0]
    routing = FakeRouting(main=[primary], detours=parsed_recorded_detours())

    options = _options(routing, recorded_departure_utc)

    planned_vias = [candidate.via for candidate in detour_points(primary.candidate.timeline)]
    assert len(options.routes) == 3
    assert routing.detour_vias == planned_vias[: len(routing.detour_vias)]
    assert options.notices == ()


def test_detour_longer_than_limit_is_rejected(recorded_departure_utc: datetime) -> None:
    primary = parsed_recorded_routes()[0]
    body = recorded_detour_body(0)
    body["routes"][0]["sections"][0]["summary"]["length"] = 2 * primary.candidate.length_m
    too_long = parse_routes(body, source="detour")[0]
    routing = FakeRouting(main=[primary], detours=[too_long])

    options = _options(routing, recorded_departure_utc)

    assert [option.candidate for option in options.routes] == [primary.candidate]


def test_single_route_notice_wording(recorded_departure_utc: datetime) -> None:
    routing = FakeRouting(main=[parsed_recorded_routes()[0]], detours=[None, None, None, None])

    options = _options(routing, recorded_departure_utc)

    assert len(routing.detour_vias) == 4
    assert options.notices == ("Only 1 distinct truck route was found between these points.",)


def test_two_route_notice_wording(recorded_departure_utc: datetime) -> None:
    routing = FakeRouting(main=parsed_recorded_routes()[:2])

    options = _options(routing, recorded_departure_utc)

    assert options.notices == ("Only 2 distinct truck routes were found between these points.",)


def test_ids_labels_and_sources(recorded_departure_utc: datetime) -> None:
    primary = parsed_recorded_routes()[0]
    detours = parsed_recorded_detours()
    routing = FakeRouting(main=[primary], detours=detours)

    options = _options(routing, recorded_departure_utc)

    assert [option.id for option in options.routes] == ["route-1", "route-2", "route-3"]
    assert [option.candidate.source for option in options.routes] == ["here", "detour", "detour"]
    expected_labels = [
        f"Via {' / '.join(route.candidate.labels)}"
        for route in [primary, *(detour for detour in detours[:2] if detour is not None)]
    ]
    assert [option.label for option in options.routes] == expected_labels


def test_repeated_label_gets_route_number(recorded_departure_utc: datetime) -> None:
    primary = parsed_recorded_routes()[0]
    same_roads = parsed_recorded_detours()[2]
    assert same_roads is not None
    assert same_roads.candidate.labels == primary.candidate.labels
    routing = FakeRouting(main=[primary], detours=[same_roads])

    options = _options(routing, recorded_departure_utc)

    base_label = f"Via {' / '.join(primary.candidate.labels)}"
    assert [option.label for option in options.routes] == [
        base_label,
        f"{base_label} (Route 2)",
    ]
