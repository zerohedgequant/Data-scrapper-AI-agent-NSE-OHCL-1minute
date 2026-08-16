from __future__ import annotations

import pandas as pd

from .exceptions import DataValidationError


COLUMNS = [
    "timestamp",
    "open",
    "high",
    "low",
    "close",
    "volume",
    "open_interest",
]


def normalize_candles(
    candles: list[list],
    *,
    symbol: str,
    instrument_key: str,
) -> pd.DataFrame:
    if not candles:
        return pd.DataFrame(
            columns=[
                "timestamp",
                "instrument_key",
                "symbol",
                "open",
                "high",
                "low",
                "close",
                "volume",
                "open_interest",
            ]
        )

    bad_width = [row for row in candles if len(row) < 7]
    if bad_width:
        raise DataValidationError(
            f"{len(bad_width)} candle rows contain fewer than 7 fields."
        )

    df = pd.DataFrame([row[:7] for row in candles], columns=COLUMNS)

    try:
        df["timestamp"] = (
            pd.to_datetime(df["timestamp"], utc=True)
            .dt.tz_convert("Asia/Kolkata")
        )
    except Exception as exc:
        raise DataValidationError("Invalid candle timestamp.") from exc

    numeric = ["open", "high", "low", "close", "volume", "open_interest"]
    for col in numeric:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    if df[numeric].isna().any().any():
        raise DataValidationError("Candle data contains non-numeric/null values.")

    price_cols = ["open", "high", "low", "close"]
    if (df[price_cols] <= 0).any().any():
        raise DataValidationError("Candle data contains non-positive prices.")

    if (df["volume"] < 0).any() or (df["open_interest"] < 0).any():
        raise DataValidationError("Volume/open interest cannot be negative.")

    row_max = df[["open", "close", "low"]].max(axis=1)
    row_min = df[["open", "close", "high"]].min(axis=1)

    if (df["high"] < row_max).any():
        raise DataValidationError("OHLC integrity failure: high is too low.")

    if (df["low"] > row_min).any():
        raise DataValidationError("OHLC integrity failure: low is too high.")

    df["instrument_key"] = instrument_key
    df["symbol"] = symbol.upper()

    df = (
        df[
            [
                "timestamp",
                "instrument_key",
                "symbol",
                "open",
                "high",
                "low",
                "close",
                "volume",
                "open_interest",
            ]
        ]
        .drop_duplicates(subset=["timestamp"], keep="last")
        .sort_values("timestamp")
        .reset_index(drop=True)
    )

    return df
