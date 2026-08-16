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
    def job_key(self):
        return f"{self.instrument_key}|1m|{self.start_date}|{self.end_date}"

def month_chunks(start: date, end: date):
    if start > end: raise ValueError("start must be <= end")
    cur = start
    while cur <= end:
        last = calendar.monthrange(cur.year,cur.month)[1]
        chunk_end = min(date(cur.year,cur.month,last),end)
        yield cur, chunk_end
        if chunk_end == end: break
        cur = date(cur.year + (cur.month==12), (cur.month%12)+1, 1)
