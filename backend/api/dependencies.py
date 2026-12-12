from __future__ import annotations

from functools import cache

import httpx

from integrations.http import create_client


@cache
def shared_http_client() -> httpx.Client:
    return create_client()
