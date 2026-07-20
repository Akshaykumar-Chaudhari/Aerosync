"""
Real public data source: OpenSky Network (https://opensky-network.org).

Important, honest caveat: OpenSky provides live ADS-B *position* data (lat/lon,
altitude, velocity, on-ground flag) for aircraft currently being tracked. It does
NOT provide airline schedules, delay minutes, or gate/crew information — there is
no free, keyless public API that provides that. This client is used by the
Resource Agent purely to answer "is this tail number currently airborne, and
where" as one real signal among several — not as the source of delay data itself
(that comes from the airline's own ops data, modeled in `models.Flight`).

Anonymous access is rate-limited (roughly 400 credits/day per the OpenSky docs at
time of writing — verify current limits at https://openskynetwork.github.io/opensky-api/
before relying on this in production). Register an OpenSky account and set
OPENSKY_USERNAME / OPENSKY_PASSWORD for higher limits.
"""
import requests

from app.config import settings


class OpenSkyClient:
    def __init__(self, base_url: str | None = None):
        self.base_url = base_url or settings.opensky_base_url
        self.auth = None
        if settings.opensky_username and settings.opensky_password:
            self.auth = (settings.opensky_username, settings.opensky_password)

    def get_state_by_icao24(self, icao24: str, timeout: float = 10.0) -> dict | None:
        """
        Look up the live state vector for a specific aircraft by its ICAO24 hex address
        (not the same as the IATA tail number — see icao24_lookup.py for that mapping
        in a production system). Returns None if the aircraft isn't currently airborne
        / being tracked, which is a normal outcome, not an error.
        """
        resp = requests.get(
            f"{self.base_url}/states/all",
            params={"icao24": icao24.lower()},
            auth=self.auth,
            timeout=timeout,
        )
        resp.raise_for_status()
        payload = resp.json()
        states = payload.get("states") or []
        if not states:
            return None

        s = states[0]
        return {
            "icao24": s[0],
            "callsign": (s[1] or "").strip(),
            "origin_country": s[2],
            "longitude": s[5],
            "latitude": s[6],
            "baro_altitude_m": s[7],
            "on_ground": s[8],
            "velocity_mps": s[9],
            "true_track_deg": s[10],
        }
