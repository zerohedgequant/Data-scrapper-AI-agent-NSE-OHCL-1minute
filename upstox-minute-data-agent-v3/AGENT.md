# Agent contract

## Mission
Build and maintain a reproducible NSE 1-minute research data lake from Upstox.

## Universe rule
The agent MUST discover its working universe from the official current Upstox NSE
BOD master. It must not depend on a hand-maintained ticker list in production.

Current equity definition:
- `segment == NSE_EQ`
- `instrument_type == EQ`
- non-empty `instrument_key`
- non-empty `trading_symbol`

The complete BOD master is always archived so later logic can be improved without
losing the source snapshot.

## Safety / integrity
1. Never place trades.
2. Never log or persist access tokens.
3. Never silently adjust raw OHLC for corporate actions.
4. Preserve the raw JSON response for every Fundamentals request.
5. Stop on authentication failure.
6. Retry rate limits/server/network errors.
7. Isolate ordinary permanent per-symbol errors and continue.
8. Mark a market-data job complete only after atomic Parquet write.
9. Save checksum + quality metadata for each partition.
10. Archive universe snapshots for point-in-time research from the date collection begins.
