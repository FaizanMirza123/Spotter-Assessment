from __future__ import annotations

import re

_API_KEY_PATTERN = re.compile(r"apiKey=[^&\s]+")


def redact(text: str) -> str:
    return _API_KEY_PATTERN.sub("apiKey=***", text)


class UpstreamError(Exception):
    def __init__(self, provider: str, message: str) -> None:
        super().__init__(redact(f"{provider}: {message}"))
        self.provider = provider


class UpstreamRateLimited(UpstreamError):
    pass


class UpstreamBadResponse(UpstreamError):
    pass


class RouteNotFound(Exception):
    pass
