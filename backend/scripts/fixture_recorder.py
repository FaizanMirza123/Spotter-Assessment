from __future__ import annotations

import json
import logging
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import httpx

FIXTURES_DIR = Path(__file__).resolve().parent.parent / "tests" / "fixtures"

logger = logging.getLogger(__name__)


@dataclass
class ExchangeRecorder:
    exchanges: list[dict[str, Any]] = field(default_factory=list)

    def capture(self, response: httpx.Response) -> None:
        response.read()
        try:
            body: Any = response.json()
        except ValueError:
            body = response.text
        params = {key: value for key, value in response.request.url.params.items()}
        params.pop("apiKey", None)
        self.exchanges.append(
            {
                "request": {"path": response.request.url.path, "params": params},
                "status_code": response.status_code,
                "body": body,
            }
        )

    def take(self) -> list[dict[str, Any]]:
        taken, self.exchanges = self.exchanges, []
        return taken


@dataclass
class FixtureWriter:
    secret: str
    written: list[Path] = field(default_factory=list)

    def write(self, relative_path: str, data: Any, compact: bool = False) -> None:
        path = FIXTURES_DIR / relative_path
        path.parent.mkdir(parents=True, exist_ok=True)
        if compact:
            text = json.dumps(data, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
        else:
            text = json.dumps(data, indent=2, sort_keys=True, ensure_ascii=False)
        text += "\n"
        path.write_text(text, encoding="utf-8", newline="\n")
        self.written.append(path)
        logger.info("wrote %s (%d KB)", path.relative_to(FIXTURES_DIR), len(text) // 1024)

    def assert_no_secret(self) -> None:
        leaking = [path for path in self.written if self.secret in path.read_text("utf-8")]
        if leaking:
            for path in leaking:
                path.unlink()
            raise RuntimeError(f"API key found in fixtures, deleted: {leaking}")


def recording_client(recorder: ExchangeRecorder, client: httpx.Client) -> httpx.Client:
    client.event_hooks = {"request": [], "response": [recorder.capture]}
    return client


def _open_meteo_key(params: dict[str, str]) -> str:
    return f"{params['latitude']}|{params['longitude']}"


def open_meteo_map(exchanges: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    return {
        _open_meteo_key(exchange["request"]["params"]): {
            "status_code": exchange["status_code"],
            "body": exchange["body"],
        }
        for exchange in exchanges
    }
