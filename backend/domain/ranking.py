from __future__ import annotations

import math
from collections.abc import Callable, Sequence
from dataclasses import dataclass

from domain.summary import RouteSummary

ONLY_ROUTE_REASON = "Only available route"
ALL_ROUTES_NO_TRAVEL_NOTICE = (
    "Every route has No-Travel conditions for this departure time. Consider a later departure."
)


@dataclass(frozen=True, slots=True)
class RankedRoute:
    route_key: str
    label: str
    summary: RouteSummary
    duration_s: float
    here_order: int


@dataclass(frozen=True, slots=True)
class _Criterion:
    value: Callable[[RankedRoute], float]
    describe: Callable[[float], str]
    template: str


def _format_miles(miles: float) -> str:
    return f"{miles:.1f}"


def _format_average(average: float) -> str:
    return "unknown" if math.isinf(average) else f"{average:.2f}"


def _format_duration(seconds: float) -> str:
    hours, minutes = divmod(round(seconds / 60), 60)
    return f"{hours}h {minutes:02d}m"


def _average_value(route: RankedRoute) -> float:
    average = route.summary.average_risk
    return math.inf if average is None else round(average, 2)


# D-13: No-Travel miles rank first; miles compare at 0.1 mi and average risk at 0.01.
_CRITERIA = (
    _Criterion(
        value=lambda route: round(route.summary.no_travel_mi, 1),
        describe=_format_miles,
        template="Fewest No-Travel miles: {winner} vs {runner_up} mi on {label}",
    ),
    _Criterion(
        value=lambda route: round(route.summary.severe_mi, 1),
        describe=_format_miles,
        template="Fewest Severe miles: {winner} vs {runner_up} mi on {label}",
    ),
    _Criterion(
        value=lambda route: round(route.summary.high_mi, 1),
        describe=_format_miles,
        template="Fewest High miles: {winner} vs {runner_up} mi on {label}",
    ),
    _Criterion(
        value=_average_value,
        describe=_format_average,
        template="Lowest average risk: {winner} vs {runner_up} on {label}",
    ),
    _Criterion(
        value=lambda route: route.duration_s,
        describe=_format_duration,
        template="Shortest travel time: {winner} vs {runner_up} on {label}",
    ),
)


def _sort_key(route: RankedRoute) -> tuple[float, ...]:
    return (*(criterion.value(route) for criterion in _CRITERIA), route.here_order)


def rank_routes(routes: Sequence[RankedRoute]) -> list[RankedRoute]:
    return sorted(routes, key=_sort_key)


def recommendation_reason(ranked: Sequence[RankedRoute]) -> str:
    if not ranked:
        raise ValueError("cannot explain a recommendation without routes")
    if len(ranked) == 1:
        return ONLY_ROUTE_REASON
    winner, runner_up = ranked[0], ranked[1]
    for criterion in _CRITERIA:
        winner_value, runner_up_value = criterion.value(winner), criterion.value(runner_up)
        if winner_value != runner_up_value:
            return criterion.template.format(
                winner=criterion.describe(winner_value),
                runner_up=criterion.describe(runner_up_value),
                label=runner_up.label,
            )
    return f"Tied with {runner_up.label} on every criterion; kept HERE's preferred route"


def all_routes_no_travel_notice(ranked: Sequence[RankedRoute]) -> str | None:
    if ranked and ranked[0].summary.no_travel_mi > 0:
        return ALL_ROUTES_NO_TRAVEL_NOTICE
    return None
