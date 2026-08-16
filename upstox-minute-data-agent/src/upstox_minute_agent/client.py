from __future__ import annotations

from datetime import date
import time
from urllib.parse import quote

import requests

from .exceptions import (
    AuthenticationError,
    PermanentAPIError,
    RateLimitError,
    TransientAPIError,
)


class UpstoxClient:
    BASE_URL = "https://api.upstox.com/v3/historical-candle"

    def __init__(
        self,
        access_token: str,
        timeout_seconds: float = 30.0,
        min_request_interval_seconds: float = 1.05,
        session: requests.Session | None = None,
    ):
        if not access_token:
            raise AuthenticationError(
                "UPSTOX_ACCESS_TOKEN is empty. Put the token in your local .env file."
            )

        self.access_token = access_token
        self.timeout_seconds = timeout_seconds
        self.min_request_interval_seconds = min_request_interval_seconds
        self.session = session or requests.Session()
        self._last_request_at = 0.0

    def _throttle(self):
        elapsed = time.monotonic() - self._last_request_at
        sleep_for = self.min_request_interval_seconds - elapsed
        if sleep_for > 0:
            time.sleep(sleep_for)

    def fetch_one_minute(
        self,
        instrument_key: str,
        start_date: date,
        end_date: date,
    ) -> list[list]:
        self._throttle()

        encoded_key = quote(instrument_key, safe="")
        url = (
            f"{self.BASE_URL}/{encoded_key}/minutes/1/"
            f"{end_date.isoformat()}/{start_date.isoformat()}"
        )

        headers = {
            "Accept": "application/json",
            "Authorization": f"Bearer {self.access_token}",
        }

        try:
            response = self.session.get(
                url,
                headers=headers,
                timeout=self.timeout_seconds,
            )
        except requests.RequestException as exc:
            raise TransientAPIError(str(exc)) from exc
        finally:
            self._last_request_at = time.monotonic()

        if response.status_code in (401, 403):
            raise AuthenticationError(
                f"Upstox rejected authentication (HTTP {response.status_code}). "
                "Refresh your access token."
            )

        if response.status_code == 429:
            retry_after_raw = response.headers.get("Retry-After")
            try:
                retry_after = float(retry_after_raw) if retry_after_raw else None
            except ValueError:
                retry_after = None
            raise RateLimitError("Upstox rate limit reached.", retry_after=retry_after)

        if 500 <= response.status_code <= 599:
            raise TransientAPIError(
                f"Upstox server error HTTP {response.status_code}: {response.text[:300]}"
            )

        if not response.ok:
            raise PermanentAPIError(
                f"Upstox HTTP {response.status_code}: {response.text[:500]}"
            )

        try:
            payload = response.json()
        except ValueError as exc:
            raise TransientAPIError("Upstox returned invalid JSON.") from exc

        if payload.get("status") != "success":
            raise PermanentAPIError(f"Unexpected Upstox response: {payload}")

        candles = payload.get("data", {}).get("candles", [])
        if candles is None:
            return []
        return candles
