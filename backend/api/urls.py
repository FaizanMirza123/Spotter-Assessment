from django.urls import path

from api.views.geocoding import PlaceSuggestionsView
from api.views.health import HealthView

urlpatterns = [
    path("health", HealthView.as_view(), name="health"),
    path("geocode/suggest", PlaceSuggestionsView.as_view(), name="geocode-suggest"),
]
