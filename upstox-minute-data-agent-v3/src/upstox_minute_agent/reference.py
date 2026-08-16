from __future__ import annotations
from datetime import date, datetime, timezone
from pathlib import Path
import gzip, json, os, shutil
import pandas as pd
import requests
from .exceptions import TransientAPIError

NSE_BOD_URL = "https://assets.upstox.com/market-quote/instruments/exchange/NSE.json.gz"
SUSPENDED_URL = "https://assets.upstox.com/market-quote/instruments/exchange/suspended-instrument.json.gz"

class ReferenceManager:
    def __init__(self, settings):
        self.s = settings

    def _download_gzip_json(self, url, cache):
        cache = Path(cache); cache.parent.mkdir(parents=True, exist_ok=True)
        try:
            r = requests.get(url, timeout=self.s.timeout_seconds)
            r.raise_for_status()
            records = json.loads(gzip.decompress(r.content).decode("utf-8"))
        except Exception as exc:
            raise TransientAPIError(f"Reference download failed: {url}: {exc}") from exc
        tmp = cache.with_name(cache.name + ".tmp")
        tmp.write_bytes(r.content); os.replace(tmp, cache)
        return records

    def refresh(self, snapshot_date=None):
        snapshot_date = snapshot_date or date.today()
        bod = self._download_gzip_json(NSE_BOD_URL, self.s.instrument_cache)
        suspended = self._download_gzip_json(SUSPENDED_URL, self.s.suspended_cache)

        raw_dir = self.s.data_root/"reference"/"raw"/f"snapshot_date={snapshot_date}"
        raw_dir.mkdir(parents=True, exist_ok=True)
        shutil.copy2(self.s.instrument_cache, raw_dir/"NSE.json.gz")
        shutil.copy2(self.s.suspended_cache, raw_dir/"suspended-instrument.json.gz")

        manifest = {
            "snapshot_date": snapshot_date.isoformat(),
            "fetched_at_utc": datetime.now(timezone.utc).isoformat(),
            "bod_records": len(bod),
            "suspended_records": len(suspended),
            "bod_source": NSE_BOD_URL,
            "suspended_source": SUSPENDED_URL,
        }
        (raw_dir/"reference_manifest.json").write_text(json.dumps(manifest,indent=2))
        return bod, suspended, snapshot_date

    def load_cached(self):
        if not self.s.instrument_cache.exists():
            return self.refresh()
        bod = json.loads(gzip.decompress(self.s.instrument_cache.read_bytes()).decode("utf-8"))
        suspended = []
        if self.s.suspended_cache.exists():
            suspended = json.loads(gzip.decompress(self.s.suspended_cache.read_bytes()).decode("utf-8"))
        return bod, suspended, date.today()
