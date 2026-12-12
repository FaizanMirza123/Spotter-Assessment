from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import httpx

FIXTURES_DIR = Path(__file__).resolve().parent / "fixtures"


def load_fixture(relative_path: str) -> Any:
    return json.loads((FIXTURES_DIR / relative_path).read_text(encoding="utf-8"))


def recorded_response(record: dict[str, Any]) -> httpx.Response:
    return httpx.Response(record["status_code"], json=record["body"])
