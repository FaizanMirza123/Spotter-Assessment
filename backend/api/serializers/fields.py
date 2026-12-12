from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

from django.utils.dateparse import parse_datetime
from rest_framework import serializers

MAX_LOAD_WEIGHT_LB = 80_000
DEPARTURE_PAST_TOLERANCE = timedelta(minutes=15)
DEPARTURE_HORIZON = timedelta(days=7)


class DepartureTimeField(serializers.DateTimeField):
    default_error_messages = {
        "naive": "Include a timezone offset, for example 2026-12-13T15:00:00Z.",
        "too_early": "Departure can't be more than 15 minutes in the past.",
        "too_late": "Departure must be within the next 7 days.",
    }

    def to_internal_value(self, value: Any) -> datetime:
        parsed = parse_datetime(value) if isinstance(value, str) else None
        if parsed is not None and parsed.tzinfo is None:
            self.fail("naive")
        departure = super().to_internal_value(value).astimezone(UTC)
        now_utc: datetime = self.context["now_utc"]
        if departure < now_utc - DEPARTURE_PAST_TOLERANCE:
            self.fail("too_early")
        if departure > now_utc + DEPARTURE_HORIZON:
            self.fail("too_late")
        return departure


def load_weight_field() -> serializers.IntegerField:
    return serializers.IntegerField(min_value=0, max_value=MAX_LOAD_WEIGHT_LB)
