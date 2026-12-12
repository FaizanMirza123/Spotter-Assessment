from __future__ import annotations

from typing import Any

from api.presenters.formatting import inches, iso_utc, level_name, lng_lat, miles, mph
from domain.corridor import CorridorGrid
from domain.summary import AssessedCheckpoint, RiskSegment, RouteSummary
from services.trip_planner import PlannedRoute, TripPlan


def _summary(summary: RouteSummary) -> dict[str, Any]:
    average = summary.average_risk
    return {
        "no_travel_mi": round(summary.no_travel_mi, 1),
        "severe_mi": round(summary.severe_mi, 1),
        "high_mi": round(summary.high_mi, 1),
        "moderate_mi": round(summary.moderate_mi, 1),
        "low_mi": round(summary.low_mi, 1),
        "unknown_mi": round(summary.unknown_mi, 1),
        "average_risk": None if average is None else round(average, 2),
        "max_level": level_name(summary.max_level),
    }


def _checkpoint(item: AssessedCheckpoint) -> dict[str, Any]:
    checkpoint, reading, assessment = item.checkpoint, item.reading, item.assessment
    lng, lat = lng_lat(checkpoint.coordinate)
    return {
        "index": checkpoint.index,
        "distance_mi": miles(checkpoint.distance_m),
        "owned_start_mi": miles(checkpoint.owned_start_m),
        "owned_end_mi": miles(checkpoint.owned_end_m),
        "lat": lat,
        "lng": lng,
        "eta": iso_utc(checkpoint.eta_utc),
        "forecast_time": None if reading is None else iso_utc(reading.time_utc),
        "weather": {
            "wind_mph": None if reading is None else mph(reading.wind_mph),
            "gust_mph": None if reading is None else mph(reading.gust_mph),
            "rain_in_hr": None if reading is None else inches(reading.rain_in_hr),
            "snow_in_hr": None if reading is None else inches(reading.snow_in_hr),
        },
        "levels": {
            "wind": level_name(None if assessment is None else assessment.wind_level),
            "rain": level_name(None if assessment is None else assessment.rain_level),
            "snow": level_name(None if assessment is None else assessment.snow_level),
        },
        "wind_metric": None if assessment is None else assessment.wind_metric,
        "load_rule_applied": None if assessment is None else assessment.load_rule_applied,
        "risk_level": level_name(item.level),
        "drivers": [] if assessment is None else list(assessment.drivers),
        "unknown_reason": item.unknown_reason,
    }


def _segment(segment: RiskSegment) -> dict[str, Any]:
    return {
        "level": level_name(segment.level),
        "start_mi": miles(segment.start_m),
        "end_mi": miles(segment.end_m),
        "coordinates": [lng_lat(coordinate) for coordinate in segment.coordinates],
    }


def _route(route: PlannedRoute) -> dict[str, Any]:
    return {
        "id": route.id,
        "label": route.label,
        "source": route.source,
        "rank": route.rank,
        "distance_mi": miles(route.distance_m),
        "duration_s": round(route.duration_s),
        "arrival_time": iso_utc(route.arrival_utc),
        "geometry": {
            "type": "LineString",
            "coordinates": [lng_lat(coordinate) for coordinate in route.geometry],
        },
        "risk_segments": [_segment(segment) for segment in route.risk_segments],
        "position_samples": [
            [round(seconds), *lng_lat(coordinate)] for seconds, coordinate in route.position_samples
        ],
        "summary": _summary(route.summary),
        "checkpoints": [_checkpoint(item) for item in route.checkpoints],
    }


def _corridor(corridor: CorridorGrid) -> dict[str, Any]:
    return {
        "cell_size_deg": corridor.cell_size_deg,
        "cells": [[center.lng, center.lat] for center in corridor.centers],
    }


def present_trip_plan(plan: TripPlan) -> dict[str, Any]:
    request = plan.request
    return {
        "departure_time": iso_utc(request.departure_utc),
        "load_weight_lb": request.load_weight_lb,
        "checkpoint_interval_mi": request.checkpoint_interval_mi,
        "recommended_route_id": plan.recommended_route_id,
        "recommendation_reason": plan.recommendation_reason,
        "notices": list(plan.notices),
        "routes": [_route(route) for route in plan.routes],
        "corridor": _corridor(plan.corridor),
    }
