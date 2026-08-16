from upstox_minute_agent.inventory import inventory
def test_empty_inventory(tmp_path):
    assert inventory(tmp_path)["monthly_partitions"]==0
