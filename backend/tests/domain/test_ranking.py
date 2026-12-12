from __future__ import annotations

from domain.ranking import (
    ALL_ROUTES_NO_TRAVEL_NOTICE,
    RankedRoute,
    all_routes_no_travel_notice,
    rank_routes,
    recommendation_reason,
)
from tests.builders import ranked


def _labels(routes: list[RankedRoute]) -> list[str]:
    return [route.label for route in routes]


def test_no_travel_miles_decide_first() -> None:
    routes = rank_routes([ranked("A", no_travel=5, severe=0), ranked("B", no_travel=0, severe=100)])

    assert _labels(routes) == ["B", "A"]
    assert recommendation_reason(routes) == "Fewest No-Travel miles: 0.0 vs 5.0 mi on A"


def test_severe_miles_decide_second() -> None:
    routes = rank_routes([ranked("A", severe=37.5, high=0), ranked("B", severe=0, high=200)])

    assert _labels(routes) == ["B", "A"]
    assert recommendation_reason(routes) == "Fewest Severe miles: 0.0 vs 37.5 mi on A"


def test_high_miles_decide_third() -> None:
    routes = rank_routes([ranked("A", high=50, average=0.1), ranked("B", high=12, average=2.0)])

    assert _labels(routes) == ["B", "A"]
    assert recommendation_reason(routes) == "Fewest High miles: 12.0 vs 50.0 mi on A"


def test_average_risk_decides_fourth() -> None:
    routes = rank_routes(
        [ranked("B", average=0.45, duration_s=100), ranked("A", average=0.31, duration_s=900)]
    )

    assert _labels(routes) == ["A", "B"]
    assert recommendation_reason(routes) == "Lowest average risk: 0.31 vs 0.45 on B"


def test_duration_decides_last() -> None:
    routes = rank_routes(
        [ranked("B", duration_s=54_600, here_order=0), ranked("A", duration_s=50_520, here_order=1)]
    )

    assert _labels(routes) == ["A", "B"]
    assert recommendation_reason(routes) == "Shortest travel time: 14h 02m vs 15h 10m on B"


def test_full_tie_keeps_here_order() -> None:
    routes = rank_routes([ranked("B", here_order=1), ranked("A", here_order=0)])

    assert _labels(routes) == ["A", "B"]
    assert (
        recommendation_reason(routes)
        == "Tied with B on every criterion; kept HERE's preferred route"
    )


def test_single_route_reason() -> None:
    assert recommendation_reason([ranked("A")]) == "Only available route"


def test_near_equal_miles_round_to_a_tie() -> None:
    routes = rank_routes([ranked("A", severe=12.01, high=30), ranked("B", severe=12.04, high=10)])

    assert _labels(routes) == ["B", "A"]
    assert recommendation_reason(routes) == "Fewest High miles: 10.0 vs 30.0 mi on A"


def test_unknown_average_ranks_worst() -> None:
    routes = rank_routes([ranked("A", average=None), ranked("B", average=3.9, here_order=1)])

    assert _labels(routes) == ["B", "A"]
    assert recommendation_reason(routes) == "Lowest average risk: 3.90 vs unknown on A"


def test_no_travel_notice_only_when_winner_has_no_travel_miles() -> None:
    blocked = rank_routes([ranked("A", no_travel=3), ranked("B", no_travel=8)])
    clear = rank_routes([ranked("A", no_travel=0), ranked("B", no_travel=8)])

    assert all_routes_no_travel_notice(blocked) == ALL_ROUTES_NO_TRAVEL_NOTICE
    assert all_routes_no_travel_notice(clear) is None
