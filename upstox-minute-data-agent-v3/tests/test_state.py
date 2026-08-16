from upstox_minute_agent.state import StateDB
def test_checkpoint(tmp_path):
    s=StateDB(tmp_path/"x.sqlite")
    s.running("k","market_1m","AAA","NSE_EQ|A","2025-01-01","2025-01-31")
    assert not s.completed("k")
    s.done("k",100,"x.parquet")
    assert s.completed("k")
