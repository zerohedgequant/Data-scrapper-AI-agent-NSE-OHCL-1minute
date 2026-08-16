import pytest
pytest.importorskip("pyarrow")

from datetime import date
import pandas as pd
from upstox_minute_agent.storage import CandleStore

def test_atomic_partition_and_manifest(tmp_path):
    t = pd.to_datetime(
        ["2025-01-01T09:15:00+05:30"], utc=True
    ).tz_convert("Asia/Kolkata")
    df = pd.DataFrame({
        "timestamp": t,
        "open": [1.0],
        "high": [1.0],
        "low": [1.0],
        "close": [1.0],
        "volume": [1],
        "open_interest": [0],
    })
    inst = {
        "trading_symbol": "AAA",
        "name": "AAA",
        "isin": "INEA",
        "instrument_key": "NSE_EQ|A",
    }
    f, q = CandleStore(tmp_path).write(
        df, inst, date(2025, 1, 1), date(2025, 1, 31)
    )
    assert f.exists()
    assert (f.parent / "manifest.json").exists()
    assert q["row_count"] == 1
