from django.urls import path

from api.views.geocoding import PlaceSuggestionsView
from api.views.health import HealthView
from api.views.trips import TripPlanView
from api.views.weather import CorridorWeatherView

urlpatterns = [
    path("health", HealthView.as_view(), name="health"),
    path("geocode/suggest", PlaceSuggestionsView.as_view(), name="geocode-suggest"),
    path("trips/plan", TripPlanView.as_view(), name="trips-plan"),
    path("weather/corridor", CorridorWeatherView.as_view(), name="weather-corridor"),
]
