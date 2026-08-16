from datetime import date

from upstox_minute_agent.planner import DownloadJob
from upstox_minute_agent.state import StateDB


def test_checkpoint_resume(tmp_path):
    db = StateDB(tmp_path / "state.sqlite3")
    job = DownloadJob(
        symbol="RELIANCE",
        instrument_key="NSE_EQ|INE002A01018",
        start_date=date(2025, 1, 1),
        end_date=date(2025, 1, 31),
    )

    assert not db.is_completed(job)

    db.mark_running(job)
    db.mark_completed(job, 123, "x.parquet")

    assert db.is_completed(job)
    assert db.summary() == [("completed", 1, 123)]
