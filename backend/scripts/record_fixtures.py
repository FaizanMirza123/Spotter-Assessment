from __future__ import annotations

import argparse
import logging
import os
from collections.abc import Callable

import django
import httpx

from integrations.here_geocoding import suggest_places
from integrations.http import create_client
from scripts.fixture_recorder import ExchangeRecorder, FixtureWriter, recording_client

logger = logging.getLogger(__name__)


class Session:
    def __init__(self, api_key: str) -> None:
        self.api_key = api_key
        self.recorder = ExchangeRecorder()
        self.client: httpx.Client = recording_client(self.recorder, create_client())
        self.writer = FixtureWriter(secret=api_key)


def record_autosuggest(session: Session) -> None:
    suggest_places("Denver", session.client, session.api_key)
    (exchange,) = session.recorder.take()
    session.writer.write("here/autosuggest_denver.json", exchange)


SUBCOMMANDS: dict[str, Callable[[Session], None]] = {
    "autosuggest": record_autosuggest,
}


def main() -> None:
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
    django.setup()
    from django.conf import settings

    parser = argparse.ArgumentParser(description="Record real API responses as test fixtures.")
    parser.add_argument("subcommand", choices=[*SUBCOMMANDS, "all"])
    subcommand = parser.parse_args().subcommand

    if not settings.HERE_API_KEY:
        raise SystemExit("HERE_API_KEY is not set in backend/.env")
    session = Session(api_key=settings.HERE_API_KEY)
    selected = SUBCOMMANDS.values() if subcommand == "all" else [SUBCOMMANDS[subcommand]]
    try:
        for record in selected:
            record(session)
    finally:
        session.client.close()
        session.writer.assert_no_secret()
    logger.info(
        "recorded %d fixture file(s), no API key found in them", len(session.writer.written)
    )


if __name__ == "__main__":
    main()
