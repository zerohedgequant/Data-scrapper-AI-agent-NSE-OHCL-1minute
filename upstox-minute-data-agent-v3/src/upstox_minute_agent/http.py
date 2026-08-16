from __future__ import annotations
import time, requests
from .exceptions import AuthenticationError, RateLimitError, TransientAPIError, PermanentAPIError

class AuthenticatedHTTP:
    def __init__(self, token: str, timeout: float, min_interval: float):
        if not token:
            raise AuthenticationError("UPSTOX_ACCESS_TOKEN is empty.")
        self.token, self.timeout, self.min_interval = token, timeout, min_interval
        self.session = requests.Session()
        self._last = 0.0

    def get_json(self, url: str, params: dict | None = None):
        elapsed = time.monotonic() - self._last
        if elapsed < self.min_interval:
            time.sleep(self.min_interval - elapsed)
        try:
            r = self.session.get(
                url, params=params,
                headers={"Accept":"application/json","Authorization":f"Bearer {self.token}"},
                timeout=self.timeout
            )
        except requests.RequestException as exc:
            raise TransientAPIError(str(exc)) from exc
        finally:
            self._last = time.monotonic()

        if r.status_code in (401,403):
            raise AuthenticationError(f"Authentication rejected: HTTP {r.status_code}")
        if r.status_code == 429:
            raw = r.headers.get("Retry-After")
            try: retry_after = float(raw) if raw else None
            except ValueError: retry_after = None
            raise RateLimitError("Rate limit reached.", retry_after)
        if 500 <= r.status_code <= 599:
            raise TransientAPIError(f"Server error HTTP {r.status_code}: {r.text[:300]}")
        if not r.ok:
            raise PermanentAPIError(f"HTTP {r.status_code}: {r.text[:500]}")
        try:
            return r.json()
        except ValueError as exc:
            raise TransientAPIError("Invalid JSON response.") from exc
