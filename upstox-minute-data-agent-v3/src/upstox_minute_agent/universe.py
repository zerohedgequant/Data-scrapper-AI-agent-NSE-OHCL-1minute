from __future__ import annotations
from datetime import datetime, timezone, date
from pathlib import Path
import json
import pandas as pd

FIELDS = [
    "trading_symbol","name","isin","instrument_key","exchange_token","exchange",
    "segment","instrument_type","security_type","lot_size","tick_size"
]

def discover_all_equities(bod_records: list[dict], suspended_records: list[dict]) -> list[dict]:
    suspended_keys = {
        str(r.get("instrument_key"))
        for r in suspended_records
        if r.get("instrument_key")
    }
    rows, seen = [], set()
    for r in bod_records:
        if str(r.get("segment","")).upper() != "NSE_EQ": continue
        if str(r.get("instrument_type","")).upper() != "EQ": continue
        key, symbol = r.get("instrument_key"), r.get("trading_symbol")
        if not key or not symbol or key in seen: continue
        seen.add(key)
        row = {k:r.get(k) for k in FIELDS}
        row["trading_symbol"] = str(symbol).upper()
        row["is_suspended_snapshot"] = str(key) in suspended_keys
        rows.append(row)
    rows.sort(key=lambda x:(x["trading_symbol"], str(x.get("isin") or "")))
    return rows

def materialize_universe(rows: list[dict], data_root: Path, snapshot_date: date):
    out = Path(data_root)/"reference"/"universe"/f"snapshot_date={snapshot_date}"
    out.mkdir(parents=True, exist_ok=True)
    df = pd.DataFrame(rows)
    csv = out/"all_nse_equities.csv"
    parquet = out/"all_nse_equities.parquet"
    df.to_csv(csv,index=False)
    df.to_parquet(parquet,index=False,compression="zstd")
    manifest = {
        "snapshot_date": snapshot_date.isoformat(),
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "equity_count": len(df),
        "suspended_count": int(df["is_suspended_snapshot"].sum()) if len(df) else 0,
        "definition": {"segment":"NSE_EQ","instrument_type":"EQ"},
    }
    (out/"universe_manifest.json").write_text(json.dumps(manifest,indent=2))
    return rows, out, manifest
