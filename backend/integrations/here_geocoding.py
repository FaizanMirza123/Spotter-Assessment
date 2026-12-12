from __future__ import annotations

from dataclasses import dataclass

import httpx

from domain.geo import Coordinate
from integrations.errors import UpstreamBadResponse
from integrations.http import get_json

AUTOSUGGEST_URL = "https://autosuggest.search.hereapi.com/v1/autosuggest"
PROVIDER = "here"
SEARCH_CENTER = "39.8283,-98.5795"
COUNTRY_FILTER = "countryCode:USA,CAN"
SUGGESTION_LIMIT = 6
LANGUAGE = "en-US"


@dataclass(frozen=True, slots=True)
class PlaceSuggestion:
    id: str
    label: str
    coordinate: Coordinate


def _suggestion(item: dict) -> PlaceSuggestion:
    address = item.get("address") or {}
    position = item["position"]
    return PlaceSuggestion(
        id=item["id"],
        label=address.get("label") or item["title"],
        coordinate=Coordinate(lat=float(position["lat"]), lng=float(position["lng"])),
    )


def suggest_places(query: str, client: httpx.Client, api_key: str) -> list[PlaceSuggestion]:
    payload = get_json(
        client,
        AUTOSUGGEST_URL,
        params={
            "q": query,
            "at": SEARCH_CENTER,
            "in": COUNTRY_FILTER,
            "limit": str(SUGGESTION_LIMIT),
            "lang": LANGUAGE,
            "apiKey": api_key,
        },
        provider=PROVIDER,
    )
    try:
        return [_suggestion(item) for item in payload["items"] if "position" in item]
    except (KeyError, TypeError, ValueError) as exc:
        raise UpstreamBadResponse(PROVIDER, "unexpected autosuggest response") from exc
