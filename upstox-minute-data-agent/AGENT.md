# Agent Design

The agent runs a deterministic autonomous loop:

```text
Load configuration
       ↓
Load/refresh NSE instrument master
       ↓
Resolve symbols → instrument_key
       ↓
Split requested dates into monthly jobs
       ↓
Check SQLite checkpoint
       ↓
Skip completed jobs
       ↓
Request Upstox V3 1-minute candles
       ↓
Validate and normalize data
       ↓
Atomic Parquet write
       ↓
Mark job completed
       ↓
Continue
```

## Safety rules

1. No broker order endpoints exist in this repository.
2. Authentication errors stop the run immediately.
3. Rate-limit and server failures are retried with exponential backoff.
4. A job is marked complete only after a successful atomic Parquet write.
5. Existing completed partitions are skipped unless `--force` is supplied.
6. Tokens are read from environment variables only.

## Why no LLM is required

Downloading market data is a deterministic infrastructure task. Using an LLM to improvise HTTP requests or file writes would make the pipeline less reproducible. The "agent" capability comes from autonomous planning, checkpointing, validation, retries, and resume behavior.
