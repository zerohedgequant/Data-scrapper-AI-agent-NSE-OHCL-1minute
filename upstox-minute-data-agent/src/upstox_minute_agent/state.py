from __future__ import annotations

from pathlib import Path
import sqlite3
from datetime import datetime, timezone

from .planner import DownloadJob


SCHEMA = """
CREATE TABLE IF NOT EXISTS jobs (
    job_key TEXT PRIMARY KEY,
    symbol TEXT NOT NULL,
    instrument_key TEXT NOT NULL,
    start_date TEXT NOT NULL,
    end_date TEXT NOT NULL,
    status TEXT NOT NULL,
    row_count INTEGER NOT NULL DEFAULT 0,
    attempts INTEGER NOT NULL DEFAULT 0,
    file_path TEXT,
    error TEXT,
    updated_at TEXT NOT NULL
);
"""


class StateDB:
    def __init__(self, path: Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as conn:
            conn.execute(SCHEMA)

    def _connect(self):
        return sqlite3.connect(self.path)

    @staticmethod
    def _now():
        return datetime.now(timezone.utc).isoformat()

    def is_completed(self, job: DownloadJob) -> bool:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT status FROM jobs WHERE job_key = ?",
                (job.job_key,),
            ).fetchone()
        return bool(row and row[0] == "completed")

    def mark_running(self, job: DownloadJob):
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO jobs (
                    job_key, symbol, instrument_key, start_date, end_date,
                    status, attempts, updated_at
                )
                VALUES (?, ?, ?, ?, ?, 'running', 1, ?)
                ON CONFLICT(job_key) DO UPDATE SET
                    status='running',
                    attempts=jobs.attempts + 1,
                    error=NULL,
                    updated_at=excluded.updated_at
                """,
                (
                    job.job_key,
                    job.symbol,
                    job.instrument_key,
                    job.start_date.isoformat(),
                    job.end_date.isoformat(),
                    self._now(),
                ),
            )

    def mark_completed(self, job: DownloadJob, row_count: int, file_path: str):
        with self._connect() as conn:
            conn.execute(
                """
                UPDATE jobs
                SET status='completed',
                    row_count=?,
                    file_path=?,
                    error=NULL,
                    updated_at=?
                WHERE job_key=?
                """,
                (row_count, file_path, self._now(), job.job_key),
            )

    def mark_failed(self, job: DownloadJob, error: str):
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO jobs (
                    job_key, symbol, instrument_key, start_date, end_date,
                    status, attempts, error, updated_at
                )
                VALUES (?, ?, ?, ?, ?, 'failed', 1, ?, ?)
                ON CONFLICT(job_key) DO UPDATE SET
                    status='failed',
                    error=excluded.error,
                    updated_at=excluded.updated_at
                """,
                (
                    job.job_key,
                    job.symbol,
                    job.instrument_key,
                    job.start_date.isoformat(),
                    job.end_date.isoformat(),
                    error[:2000],
                    self._now(),
                ),
            )

    def summary(self):
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT status, COUNT(*), COALESCE(SUM(row_count), 0)
                FROM jobs
                GROUP BY status
                ORDER BY status
                """
            ).fetchall()
        return rows

    def recent_failures(self, limit: int = 20):
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT symbol, start_date, end_date, error, updated_at
                FROM jobs
                WHERE status='failed'
                ORDER BY updated_at DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
        return rows
