from __future__ import annotations

import time
from collections.abc import Mapping
from typing import Any

import httpx

from integrations.errors import UpstreamBadResponse, UpstreamError, UpstreamRateLimited

TIMEOUT = httpx.Timeout(10.0, connect=5.0)
RETRY_DELAY_S = 0.5
USER_AGENT = "truck-route-safety-planner/1.0"


def create_client() -> httpx.Client:
    return httpx.Client(timeout=TIMEOUT, headers={"User-Agent": USER_AGENT})


def _describe(url: str, params: Mapping[str, str]) -> str:
    return str(httpx.URL(url, params=dict(params)))


def _send(
    client: httpx.Client, url: str, params: Mapping[str, str], provider: str
) -> httpx.Response:
    try:
        first = client.get(url, params=dict(params))
        if first.status_code < 500:
            return first
    except httpx.TransportError:
        pass
    time.sleep(RETRY_DELAY_S)
    try:
        return client.get(url, params=dict(params))
    except httpx.TransportError as exc:
        raise UpstreamError(
            provider, f"{type(exc).__name__} calling {_describe(url, params)}"
        ) from exc


def get_json(client: httpx.Client, url: str, *, params: Mapping[str, str], provider: str) -> Any:
    response = _send(client, url, params, provider)
    if response.status_code == 429:
        raise UpstreamRateLimited(provider, f"rate limited calling {_describe(url, params)}")
    if response.is_error:
        raise UpstreamError(
            provider, f"HTTP {response.status_code} calling {_describe(url, params)}"
        )
    try:
        return response.json()
    except ValueError as exc:
        raise UpstreamBadResponse(
            provider, f"non-JSON response from {_describe(url, params)}"
        ) from exc
