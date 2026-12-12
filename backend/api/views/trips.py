from __future__ import annotations

from django.utils import timezone
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from api.dependencies import here_routing, open_meteo_weather
from api.presenters.trip_plan import present_trip_plan
from api.serializers.trips import TripPlanRequestSerializer
from services.trip_planner import plan_trip


class TripPlanView(APIView):
    throttle_scope = "plan"

    def post(self, request: Request) -> Response:
        now_utc = timezone.now()
        serializer = TripPlanRequestSerializer(data=request.data, context={"now_utc": now_utc})
        serializer.is_valid(raise_exception=True)
        plan = plan_trip(
            serializer.to_trip_request(), now_utc, here_routing(), open_meteo_weather()
        )
        return Response(present_trip_plan(plan))
