from __future__ import annotations

from datetime import date
from pathlib import Path
import os

import pandas as pd


class ParquetStore:
    def __init__(self, data_root: Path):
        self.data_root = Path(data_root)

    def path_for(self, symbol: str, start_date: date) -> Path:
        return (
            self.data_root
            / "1min"
            / "NSE"
            / symbol.upper()
            / f"year={start_date.year:04d}"
            / f"month={start_date.month:02d}"
            / "candles.parquet"
        )

    def write_month(
        self,
        df: pd.DataFrame,
        *,
        symbol: str,
        start_date: date,
    ) -> Path:
        path = self.path_for(symbol, start_date)
        path.parent.mkdir(parents=True, exist_ok=True)

        tmp = path.with_name(path.name + ".tmp")
        df.to_parquet(tmp, index=False, compression="zstd")
        os.replace(tmp, path)
        return path
