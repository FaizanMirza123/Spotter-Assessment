from __future__ import annotations

from typing import Any

from rest_framework import serializers

from api.serializers.fields import DepartureTimeField, load_weight_field
from domain.corridor import CELL_SIZES_DEG, MAX_CELLS
from domain.geo import Coordinate
from services.corridor_weather import CorridorRequest

INVALID_CELL_MESSAGE = "Each cell must be [lng, lat] with lng in [-180, 180] and lat in [-90, 90]."


class CorridorRequestSerializer(serializers.Serializer):
    departure_time = DepartureTimeField()
    load_weight_lb = load_weight_field()
    cell_size_deg = serializers.ChoiceField(choices=CELL_SIZES_DEG)
    cells = serializers.ListField(
        child=serializers.ListField(child=serializers.FloatField(), min_length=2, max_length=2),
        min_length=1,
        max_length=MAX_CELLS,
    )

    def validate_cells(self, cells: list[list[float]]) -> list[list[float]]:
        if any(not (-180 <= lng <= 180 and -90 <= lat <= 90) for lng, lat in cells):
            raise serializers.ValidationError(INVALID_CELL_MESSAGE)
        return cells

    def to_corridor_request(self) -> CorridorRequest:
        data: dict[str, Any] = self.validated_data
        return CorridorRequest(
            departure_utc=data["departure_time"],
            load_weight_lb=data["load_weight_lb"],
            cells=tuple(Coordinate(lat=lat, lng=lng) for lng, lat in data["cells"]),
        )
