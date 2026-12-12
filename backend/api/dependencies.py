from __future__ import annotations

from functools import cache

import httpx
from django.conf import settings
from django.core.cache import cache as django_cache

from integrations.here_routing import HereRouting
from integrations.http import create_client
from integrations.open_meteo import OpenMeteoWeather


@cache
def shared_http_client() -> httpx.Client:
    return create_client()


def here_routing() -> HereRouting:
    return HereRouting(client=shared_http_client(), api_key=settings.HERE_API_KEY)


def open_meteo_weather() -> OpenMeteoWeather:
    return OpenMeteoWeather(client=shared_http_client(), cache=django_cache)
