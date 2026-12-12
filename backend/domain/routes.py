from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from domain.timeline import RouteTimeline

RouteSource = Literal["here", "detour"]


@dataclass(frozen=True, slots=True)
class RouteCandidate:
    source: RouteSource
    labels: tuple[str, ...]
    timeline: RouteTimeline
    length_m: float
    duration_s: float
    here_index: int
