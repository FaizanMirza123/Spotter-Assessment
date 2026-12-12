from __future__ import annotations

from typing import Any

from integrations.here_geocoding import PlaceSuggestion


def present_suggestions(suggestions: list[PlaceSuggestion]) -> dict[str, Any]:
    return {
        "suggestions": [
            {
                "id": suggestion.id,
                "label": suggestion.label,
                "lat": suggestion.coordinate.lat,
                "lng": suggestion.coordinate.lng,
            }
            for suggestion in suggestions
        ]
    }
