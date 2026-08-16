# Upstox 1-Minute Data Agent

A standalone, GitHub-ready autonomous data-ingestion agent for downloading **1-minute NSE historical candles from Upstox V3**.

It is deliberately separated from any trading or strategy code. It only handles market-data ingestion.

## What it does

- Resolves NSE cash-equity symbols to Upstox `instrument_key`
- Downloads 1-minute historical candles month-by-month
- Supports Upstox history from January 2022 onward
- Validates OHLCV/OI rows
- Stores partitioned Parquet files
- Tracks every job in SQLite
- Retries transient errors with exponential backoff
- Resumes after interruption without redownloading completed months
- Stops safely on authentication failures
- Supports a single symbol, comma-separated symbols, or a symbols text file
- Includes tests and a GitHub Actions CI workflow

## Repository structure

```text
upstox-minute-data-agent/
├── .env.example
├── .gitignore
├── LICENSE
├── README.md
├── AGENT.md
├── pyproject.toml
├── requirements.txt
├── src/
│   └── upstox_minute_agent/
│       ├── __init__.py
│       ├── __main__.py
│       ├── agent.py
│       ├── cli.py
│       ├── client.py
│       ├── config.py
│       ├── exceptions.py
│       ├── instruments.py
│       ├── planner.py
│       ├── state.py
│       ├── storage.py
│       └── validator.py
└── tests/
    ├── test_planner.py
    ├── test_state.py
    └── test_validator.py
```

## 1. Clone and install

```bash
git clone https://github.com/YOUR_USERNAME/upstox-minute-data-agent.git
cd upstox-minute-data-agent

python3 -m venv .venv
source .venv/bin/activate

pip install -U pip
pip install -e .
```

## 2. Configure token

```bash
cp .env.example .env
```

Edit `.env`:

```env
UPSTOX_ACCESS_TOKEN=put_your_current_access_token_here
```

Never commit `.env`.

## 3. Refresh instrument master

```bash
upstox-minute-agent refresh-master
```

## 4. Test one month first

```bash
upstox-minute-agent download \
  --symbols RELIANCE \
  --start 2025-01-01 \
  --end 2025-01-31
```

## 5. Download multiple stocks

```bash
upstox-minute-agent download \
  --symbols RELIANCE,TCS,INFY,HDFCBANK,ICICIBANK \
  --start 2022-01-01 \
  --end 2026-08-16
```

Or create `symbols.txt`:

```text
RELIANCE
TCS
INFY
HDFCBANK
ICICIBANK
```

Then:

```bash
upstox-minute-agent download \
  --symbols-file symbols.txt \
  --start 2022-01-01 \
  --end 2026-08-16
```

## 6. Check status

```bash
upstox-minute-agent status
```

## Data layout

```text
data/
└── 1min/
    └── NSE/
        └── RELIANCE/
            └── year=2025/
                └── month=01/
                    └── candles.parquet
```

Columns:

```text
timestamp
instrument_key
symbol
open
high
low
close
volume
open_interest
```

`timestamp` is stored timezone-aware in `Asia/Kolkata`.

## Resume behavior

If the process stops after downloading some months, rerun the same command. Completed jobs are recorded in SQLite and skipped.

## GitHub note

Do **not** commit the downloaded market data, `.env`, access tokens, SQLite state DB, or logs. `.gitignore` already excludes these.

This repo is an ingestion agent only. It contains no order-placement code and cannot place trades.
