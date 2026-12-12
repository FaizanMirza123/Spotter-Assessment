from __future__ import annotations

import logging
from collections.abc import Iterator

import httpx
import pytest
import respx

from integrations.errors import (
    UpstreamBadResponse,
    UpstreamError,
    UpstreamRateLimited,
    redact,
)
from integrations.http import create_client, get_json

URL = "https://upstream.example/data"
PARAMS = {"q": "denver", "apiKey": "secret123"}


@pytest.fixture
def client() -> Iterator[httpx.Client]:
    with create_client() as http_client:
        yield http_client


def _get(client: httpx.Client) -> object:
    return get_json(client, URL, params=PARAMS, provider="example")


def test_retries_once_on_502_then_succeeds(
    http_mock: respx.MockRouter, client: httpx.Client
) -> None:
    route = http_mock.get(URL).mock(
        side_effect=[httpx.Response(502), httpx.Response(200, json={"ok": True})]
    )

    assert _get(client) == {"ok": True}
    assert route.call_count == 2


def test_gives_up_after_second_server_error(
    http_mock: respx.MockRouter, client: httpx.Client
) -> None:
    route = http_mock.get(URL).mock(return_value=httpx.Response(503))

    with pytest.raises(UpstreamError):
        _get(client)
    assert route.call_count == 2


def test_does_not_retry_client_error(http_mock: respx.MockRouter, client: httpx.Client) -> None:
    route = http_mock.get(URL).mock(return_value=httpx.Response(400))

    with pytest.raises(UpstreamError) as raised:
        _get(client)
    assert not isinstance(raised.value, UpstreamRateLimited)
    assert route.call_count == 1


def test_rate_limit_is_not_retried(http_mock: respx.MockRouter, client: httpx.Client) -> None:
    route = http_mock.get(URL).mock(return_value=httpx.Response(429))

    with pytest.raises(UpstreamRateLimited):
        _get(client)
    assert route.call_count == 1


def test_timeout_is_retried_then_raised(http_mock: respx.MockRouter, client: httpx.Client) -> None:
    route = http_mock.get(URL).mock(side_effect=httpx.ConnectTimeout("timed out"))

    with pytest.raises(UpstreamError):
        _get(client)
    assert route.call_count == 2


def test_non_json_body_raises_bad_response(
    http_mock: respx.MockRouter, client: httpx.Client
) -> None:
    http_mock.get(URL).mock(return_value=httpx.Response(200, text="<html>oops</html>"))

    with pytest.raises(UpstreamBadResponse):
        _get(client)


def test_error_message_redacts_api_key(http_mock: respx.MockRouter, client: httpx.Client) -> None:
    http_mock.get(URL).mock(side_effect=httpx.ConnectTimeout("timed out"))

    with pytest.raises(UpstreamError) as raised:
        _get(client)
    assert "apiKey=***" in str(raised.value)
    assert "secret123" not in str(raised.value)


def test_redact_keeps_other_params() -> None:
    assert redact("a=1&apiKey=x&b=2") == "a=1&apiKey=***&b=2"


def test_request_logs_never_contain_api_key(
    http_mock: respx.MockRouter, client: httpx.Client, caplog: pytest.LogCaptureFixture
) -> None:
    http_mock.get(URL).mock(return_value=httpx.Response(200, json={"ok": True}))
    caplog.set_level(logging.INFO)

    _get(client)

    assert "secret123" not in caplog.text
