# Upstox NSE 1-Minute Research Data Agent v3

A standalone, GitHub-ready market-data ingestion agent for building a research-grade
NSE data lake from Upstox.

**No ticker list is required.** In `sync-all` mode the agent downloads the official
Upstox NSE BOD instrument master, discovers every current `NSE_EQ` equity itself,
writes a dated universe snapshot, and processes the entire universe.

This repository contains **no order-placement or trading code**.

## What v3 does

### Universe / reference layer
- Downloads the complete current Upstox NSE BOD instrument master.
- Auto-discovers every current NSE cash equity (`segment=NSE_EQ`, `instrument_type=EQ`).
- De-duplicates instruments defensively.
- Downloads the Upstox suspended-instrument master.
- Marks each discovered instrument as suspended/not suspended.
- Saves a dated point-in-time universe snapshot as CSV + Parquet.
- Archives the raw BOD and suspended JSON.GZ files.
- Keeps symbol, full name, ISIN, instrument key, exchange token, segment, type,
  security type, lot size and tick size.

### 1-minute market data
- Downloads 1-minute candles month-by-month from Upstox Historical Candle V3.
- Handles January 2022 onward.
- Stores raw OHLCV/OI; no silent corporate-action adjustment.
- Adds instrument identity metadata to every candle row.
- Writes one Parquet partition per symbol/month.
- Writes a data-quality report and SHA-256 manifest beside every partition.
- Uses SQLite checkpoints so rerunning resumes instead of starting again.
- Retries transient failures and rate limits.
- One bad symbol/month is recorded and skipped; authentication failure stops everything.

### Corporate actions
For every equity with an ISIN, the agent can fetch and preserve all corporate-action
events returned by Upstox. Documented event families include dividends, bonus issues,
stock splits and rights issues. Unknown/future event types are preserved in raw JSON.

### Full Upstox company fundamentals (optional)
`--full-fundamentals` can additionally archive:
- company profile
- corporate actions
- key ratios
- quarterly shareholding history
- competitors
- consolidated + standalone balance sheets (full statement)
- consolidated + standalone cash flows (full statement)
- consolidated + standalone income statements
- yearly + quarterly income-statement views

The complete raw response for each call is preserved before any normalization.

### Research controls
- `inventory` command: summarizes local market-data coverage.
- `catalog` command: builds DuckDB views over the Parquet lake.
- `status` command: checkpoint status and failure counts.
- `universe` command: refreshes and materializes the full current NSE equity universe.
- GitHub Actions test workflow.
- `.gitignore` protects credentials and downloaded market data.

---

## Install

```bash
git clone https://github.com/YOUR_USERNAME/upstox-minute-data-agent.git
cd upstox-minute-data-agent

python3 -m venv .venv
source .venv/bin/activate

python -m pip install --upgrade pip
pip install -e ".[dev]"

cp .env.example .env
```

Put the current token only in `.env`:

```env
UPSTOX_ACCESS_TOKEN=YOUR_CURRENT_ACCESS_TOKEN
```

Never commit `.env`.

---


## Environment check

Before a large sync, run:

```bash
upstox-minute-agent doctor
```

It verifies the access-token setting and required Python packages including
`pyarrow`, which is mandatory for Parquet output.


# Recommended workflow

## 1. Discover ALL current NSE equities automatically

```bash
upstox-minute-agent universe
```

The agent creates:

```text
data/reference/universe/snapshot_date=YYYY-MM-DD/
├── all_nse_equities.csv
├── all_nse_equities.parquet
└── universe_manifest.json
```

No manual symbol file is needed.

## 2. Test the pipeline on one month and a small limit

Before launching thousands of monthly jobs:

```bash
upstox-minute-agent sync-all \
  --start 2025-01-01 \
  --end 2025-01-31 \
  --limit 5 \
  --corporate-actions
```

`--limit` is for pipeline testing only. Remove it for the complete universe.

## 3. Full current NSE equity universe, 1-minute history

```bash
upstox-minute-agent sync-all \
  --start 2022-01-01 \
  --end 2026-08-16 \
  --corporate-actions
```

That command:
1. refreshes reference files,
2. discovers all current NSE equities,
3. saves the universe snapshot,
4. fetches corporate actions,
5. downloads all monthly 1-minute partitions,
6. checkpoints every completed unit of work.

## 4. Include the full Fundamentals suite

This is much more API-intensive:

```bash
upstox-minute-agent sync-all \
  --start 2022-01-01 \
  --end 2026-08-16 \
  --full-fundamentals
```

`--full-fundamentals` includes corporate actions automatically.

## 5. Resume

If the process is interrupted, rerun the same command.

Completed jobs are skipped.

## 6. Status

```bash
upstox-minute-agent status
```

## 7. Inventory

```bash
upstox-minute-agent inventory
```

## 8. Build DuckDB catalog

```bash
upstox-minute-agent catalog
```

The catalog is written to:

```text
.catalog/research.duckdb
```

When files exist, views include:
- `minute_bars`
- `corporate_actions`
- `universe_latest`

---

# Stored market-data schema

Every 1-minute candle carries:

```text
timestamp
trading_symbol
instrument_name
isin
instrument_key
exchange_token
exchange
segment
instrument_type
security_type
lot_size
tick_size
open
high
low
close
volume
open_interest
is_suspended_snapshot
source
interval
reference_snapshot_date
ingested_at_utc
```

The ticker and instrument/company name are therefore present inside the data itself;
they are not only encoded in folder names.

---

# Data layout

```text
data/
├── market/
│   └── 1min/
│       └── NSE/
│           ├── RELIANCE/
│           │   └── year=2025/
│           │       └── month=01/
│           │           ├── candles.parquet
│           │           ├── quality.json
│           │           └── manifest.json
│           └── ...
│
└── reference/
    ├── raw/
    │   └── snapshot_date=YYYY-MM-DD/
    │       ├── NSE.json.gz
    │       └── suspended-instrument.json.gz
    ├── universe/
    │   └── snapshot_date=YYYY-MM-DD/
    │       ├── all_nse_equities.csv
    │       ├── all_nse_equities.parquet
    │       └── universe_manifest.json
    └── fundamentals/
        └── SYMBOL/
            ├── corporate_actions/
            ├── profile/
            ├── key_ratios/
            ├── share_holdings/
            ├── competitors/
            ├── balance_sheet/
            ├── cash_flow/
            └── income_statement/
```

---

# Raw vs adjusted prices

The data lake stores raw exchange-price candles from Upstox.

Corporate actions are stored separately. The backtesting layer should choose the
correct adjustment convention later:

- execution simulation: raw prices
- split/bonus-adjusted price research
- dividend-adjusted / total-return research
- shares-outstanding-aware research

This avoids corrupting execution prices by silently back-adjusting them.

---

# Important limitation: survivorship bias

`sync-all` discovers **today's/current BOD equity universe**. It does not magically
reconstruct companies that were delisted before the agent began taking snapshots.

The repository therefore archives a dated universe every time it runs. From that day
forward, you accumulate point-in-time universe history.

For a truly point-in-time 2022–2026 cross-sectional backtest, historical listing/
delisting and historical index-constituent files must also be sourced. Do not call a
current-universe-only cross-sectional test survivorship-bias-free.

---

# Runtime / request volume

The agent is intentionally conservative. Downloading all current NSE equities across
more than four years at one request per symbol per calendar month means a very large
number of API calls. The job database exists specifically so this can run in multiple
sessions without losing progress.

Use `--limit` for smoke tests. Use `--symbols` when debugging one company. Use
`sync-all` only when you intend to build the complete lake.

---

# GitHub safety

The repository excludes:
- `.env`
- tokens
- downloaded `.parquet`
- raw API dumps
- SQLite job state
- DuckDB catalog
- caches/logs

The Git repository should contain code, tests and documentation — not your market-data
archive or credentials.
