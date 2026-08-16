from dataclasses import dataclass
from datetime import date
import calendar


@dataclass(frozen=True)
class DownloadJob:
    symbol: str
    instrument_key: str
    start_date: date
    end_date: date

    @property
    def job_key(self) -> str:
        return (
            f"{self.symbol}|{self.instrument_key}|"
            f"{self.start_date.isoformat()}|{self.end_date.isoformat()}"
        )


def month_chunks(start: date, end: date):
    """Split an inclusive date range into calendar-month chunks."""
    if start > end:
        raise ValueError("start must be <= end")

    cursor = start
    while cursor <= end:
        last_day = calendar.monthrange(cursor.year, cursor.month)[1]
        month_end = date(cursor.year, cursor.month, last_day)
        chunk_end = min(month_end, end)
        yield cursor, chunk_end

        if chunk_end == end:
            break

        if cursor.month == 12:
            cursor = date(cursor.year + 1, 1, 1)
        else:
            cursor = date(cursor.year, cursor.month + 1, 1)
