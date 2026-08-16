from datetime import date
from upstox_minute_agent.planner import month_chunks
def test_chunks():
    assert list(month_chunks(date(2024,12,20),date(2025,2,5)))==[
      (date(2024,12,20),date(2024,12,31)),(date(2025,1,1),date(2025,1,31)),(date(2025,2,1),date(2025,2,5))]
