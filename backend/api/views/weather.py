from __future__ import annotations

from django.utils import timezone
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from api.dependencies import open_meteo_weather
from api.presenters.corridor_weather import present_corridor_weather
from api.serializers.weather import CorridorRequestSerializer
from services.corridor_weather import corridor_weather


class CorridorWeatherView(APIView):
    throttle_scope = "corridor"

    def post(self, request: Request) -> Response:
        now_utc = timezone.now()
        serializer = CorridorRequestSerializer(data=request.data, context={"now_utc": now_utc})
        serializer.is_valid(raise_exception=True)
        result = corridor_weather(serializer.to_corridor_request(), now_utc, open_meteo_weather())
        return Response(present_corridor_weather(result))
