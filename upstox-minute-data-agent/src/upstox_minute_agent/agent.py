from __future__ import annotations

from datetime import date
import logging
import time

from .client import UpstoxClient
from .config import Settings
from .exceptions import (
    AuthenticationError,
    RateLimitError,
    TransientAPIError,
)
from .instruments import InstrumentMaster
from .planner import DownloadJob, month_chunks
from .state import StateDB
from .storage import ParquetStore
from .validator import normalize_candles


log = logging.getLogger(__name__)


class MinuteDataAgent:
    def __init__(self, settings: Settings):
        self.settings = settings
        self.master = InstrumentMaster(
            settings.instrument_cache,
            timeout_seconds=settings.timeout_seconds,
        )
        self.client = UpstoxClient(
            settings.access_token,
            timeout_seconds=settings.timeout_seconds,
            min_request_interval_seconds=settings.request_interval_seconds,
        )
        self.state = StateDB(settings.state_db)
        self.store = ParquetStore(settings.data_root)

    def run(
        self,
        symbols: list[str],
        start: date,
        end: date,
        *,
        refresh_master: bool = False,
        force: bool = False,
    ):
        if refresh_master:
            self.master.refresh()
        else:
            self.master.load()

        for raw_symbol in symbols:
            symbol = raw_symbol.strip().upper()
            if not symbol:
                continue

            instrument = self.master.resolve_equity(symbol)
            instrument_key = instrument["instrument_key"]

            log.info("%s -> %s", symbol, instrument_key)

            for chunk_start, chunk_end in month_chunks(start, end):
                job = DownloadJob(
                    symbol=symbol,
                    instrument_key=instrument_key,
                    start_date=chunk_start,
                    end_date=chunk_end,
                )

                if not force and self.state.is_completed(job):
                    log.info(
                        "SKIP %s %s -> %s (already completed)",
                        symbol,
                        chunk_start,
                        chunk_end,
                    )
                    continue

                self._run_job(job)

    def _run_job(self, job: DownloadJob):
        self.state.mark_running(job)

        for attempt in range(1, self.settings.max_retries + 1):
            try:
                log.info(
                    "DOWNLOAD %s %s -> %s [attempt %s/%s]",
                    job.symbol,
                    job.start_date,
                    job.end_date,
                    attempt,
                    self.settings.max_retries,
                )

                candles = self.client.fetch_one_minute(
                    job.instrument_key,
                    job.start_date,
                    job.end_date,
                )

                df = normalize_candles(
                    candles,
                    symbol=job.symbol,
                    instrument_key=job.instrument_key,
                )

                path = self.store.write_month(
                    df,
                    symbol=job.symbol,
                    start_date=job.start_date,
                )

                self.state.mark_completed(job, len(df), str(path))
                log.info(
                    "DONE %s %s rows=%d file=%s",
                    job.symbol,
                    job.start_date.strftime("%Y-%m"),
                    len(df),
                    path,
                )
                return

            except AuthenticationError:
                self.state.mark_failed(job, "Authentication failed.")
                log.error("Authentication failed. Agent is stopping.")
                raise

            except RateLimitError as exc:
                delay = exc.retry_after or min(60.0, 2 ** attempt)
                log.warning("Rate limited. Sleeping %.1fs.", delay)
                if attempt == self.settings.max_retries:
                    self.state.mark_failed(job, str(exc))
                    raise
                time.sleep(delay)

            except TransientAPIError as exc:
                delay = min(60.0, 2 ** attempt)
                log.warning("Temporary failure: %s. Sleeping %.1fs.", exc, delay)
                if attempt == self.settings.max_retries:
                    self.state.mark_failed(job, str(exc))
                    raise
                time.sleep(delay)

            except Exception as exc:
                self.state.mark_failed(job, str(exc))
                log.exception(
                    "Permanent job failure for %s %s -> %s",
                    job.symbol,
                    job.start_date,
                    job.end_date,
                )
                raise
