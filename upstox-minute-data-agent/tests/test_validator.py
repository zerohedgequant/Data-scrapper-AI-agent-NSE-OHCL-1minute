from upstox_minute_agent.validator import normalize_candles


def test_normalize_and_sort():
    candles = [
        ["2025-01-01T09:16:00+05:30", 101, 102, 100, 101.5, 20, 0],
        ["2025-01-01T09:15:00+05:30", 100, 101, 99, 100.5, 10, 0],
    ]

    df = normalize_candles(
        candles,
        symbol="TEST",
        instrument_key="NSE_EQ|TEST",
    )

    assert len(df) == 2
    assert df.iloc[0]["symbol"] == "TEST"
    assert str(df.iloc[0]["timestamp"].tz) == "Asia/Kolkata"
    assert df.iloc[0]["close"] == 100.5
