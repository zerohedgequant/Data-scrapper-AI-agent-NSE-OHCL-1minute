from __future__ import annotations

from pathlib import Path
import gzip
import json

import requests

from .exceptions import InstrumentNotFound, TransientAPIError


NSE_INSTRUMENT_URL = (
    "https://assets.upstox.com/market-quote/instruments/exchange/NSE.json.gz"
)


class InstrumentMaster:
    def __init__(self, cache_path: Path, timeout_seconds: float = 30.0):
        self.cache_path = Path(cache_path)
        self.timeout_seconds = timeout_seconds
        self._records: list[dict] | None = None

    def refresh(self) -> Path:
        self.cache_path.parent.mkdir(parents=True, exist_ok=True)

        try:
            response = requests.get(
                NSE_INSTRUMENT_URL,
                timeout=self.timeout_seconds,
            )
            response.raise_for_status()
        except requests.RequestException as exc:
            raise TransientAPIError(
                f"Could not download Upstox NSE instrument master: {exc}"
            ) from exc

        # Validate gzip/JSON before replacing a good cache.
        records = json.loads(gzip.decompress(response.content).decode("utf-8"))
        if not isinstance(records, list):
            raise ValueError("Unexpected instrument-master format.")

        tmp = self.cache_path.with_suffix(self.cache_path.suffix + ".tmp")
        tmp.write_bytes(response.content)
        tmp.replace(self.cache_path)
        self._records = records
        return self.cache_path

    def load(self, refresh: bool = False) -> list[dict]:
        if self._records is not None and not refresh:
            return self._records

        if refresh or not self.cache_path.exists():
            self.refresh()

        raw = self.cache_path.read_bytes()
        records = json.loads(gzip.decompress(raw).decode("utf-8"))
        if not isinstance(records, list):
            raise ValueError("Unexpected instrument-master format.")
        self._records = records
        return records

    def resolve_equity(self, symbol: str) -> dict:
        wanted = symbol.strip().upper()
        candidates = []

        for row in self.load():
            trading_symbol = str(row.get("trading_symbol", "")).upper()
            segment = str(row.get("segment", "")).upper()
            instrument_type = str(row.get("instrument_type", "")).upper()

            if (
                trading_symbol == wanted
                and segment == "NSE_EQ"
                and instrument_type == "EQ"
            ):
                candidates.append(row)

        if not candidates:
            raise InstrumentNotFound(
                f"NSE equity symbol '{wanted}' was not found in the current "
                "Upstox instrument master."
            )

        # Exact NSE_EQ/EQ usually gives one row. Prefer a row with an ISIN.
        candidates.sort(key=lambda x: bool(x.get("isin")), reverse=True)
        return candidates[0]
