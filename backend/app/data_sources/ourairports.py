"""
Real public data source: OurAirports (https://ourairports.com), mirrored at
https://github.com/davidmegginson/ourairports-data — public domain, community-maintained
airport reference data (name, ICAO/IATA codes, coordinates, country).

`airports_seed.json` in this repo is a pre-filtered snapshot (pulled directly from the
project's raw airports.csv) for the airports used in the seed flight set. To ingest a
different set of airports, re-run `scripts/refresh_airports.py` (see README) against the
live CSV rather than editing the snapshot by hand.
"""
import json
from pathlib import Path

DATA_PATH = Path(__file__).resolve().parent.parent.parent / "data" / "airports_seed.json"


def load_airport_records() -> list[dict]:
    with open(DATA_PATH, encoding="utf-8") as f:
        raw = json.load(f)
    return list(raw.values())
