from __future__ import annotations

from typing import Any

from rest_framework import serializers

from api.serializers.fields import DepartureTimeField, load_weight_field
from domain.geo import Coordinate, haversine_m
from domain.units import miles_to_meters
from services.trip_planner import TripRequest

CHECKPOINT_INTERVALS_MI = (10, 25, 50)
MIN_TRIP_DISTANCE_MI = 1
SAME_PLACE_MESSAGE = "Origin and destination must be different places."


class PlaceSerializer(serializers.Serializer):
    label = serializers.CharField(min_length=1, max_length=200)
    lat = serializers.FloatField(min_value=-90, max_value=90)
    lng = serializers.FloatField(min_value=-180, max_value=180)


def _coordinate(place: dict[str, Any]) -> Coordinate:
    return Coordinate(lat=place["lat"], lng=place["lng"])


class TripPlanRequestSerializer(serializers.Serializer):
    origin = PlaceSerializer()
    destination = PlaceSerializer()
    departure_time = DepartureTimeField()
    load_weight_lb = load_weight_field()
    checkpoint_interval_mi = serializers.ChoiceField(choices=CHECKPOINT_INTERVALS_MI)

    def validate(self, attrs: dict[str, Any]) -> dict[str, Any]:
        distance_m = haversine_m(_coordinate(attrs["origin"]), _coordinate(attrs["destination"]))
        if distance_m <= miles_to_meters(MIN_TRIP_DISTANCE_MI):
            raise serializers.ValidationError(SAME_PLACE_MESSAGE)
        return attrs

    def to_trip_request(self) -> TripRequest:
        data = self.validated_data
        return TripRequest(
            origin=_coordinate(data["origin"]),
            destination=_coordinate(data["destination"]),
            departure_utc=data["departure_time"],
            load_weight_lb=data["load_weight_lb"],
            checkpoint_interval_mi=data["checkpoint_interval_mi"],
        )
