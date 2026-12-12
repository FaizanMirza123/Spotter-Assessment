from __future__ import annotations

import hashlib

from django.conf import settings
from django.core.cache import cache
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from api.dependencies import shared_http_client
from api.presenters.places import present_suggestions
from api.serializers.geocoding import SuggestQuerySerializer
from integrations.here_geocoding import suggest_places

SUGGESTION_CACHE_TTL_S = 24 * 3600


def _cache_key(query: str) -> str:
    digest = hashlib.sha256(query.lower().encode("utf-8")).hexdigest()
    return f"suggest:v1:{digest}"


class PlaceSuggestionsView(APIView):
    throttle_scope = "suggest"

    def get(self, request: Request) -> Response:
        serializer = SuggestQuerySerializer(data=request.query_params)
        serializer.is_valid(raise_exception=True)
        query = serializer.validated_data["q"]
        key = _cache_key(query)
        payload = cache.get(key)
        if payload is None:
            suggestions = suggest_places(query, shared_http_client(), settings.HERE_API_KEY)
            payload = present_suggestions(suggestions)
            cache.set(key, payload, timeout=SUGGESTION_CACHE_TTL_S)
        return Response(payload)
