from upstox_minute_agent.universe import discover_all_equities
def test_discovery_filters_and_marks_suspended():
    bod=[
      {"segment":"NSE_EQ","instrument_type":"EQ","instrument_key":"NSE_EQ|A","trading_symbol":"AAA","name":"AAA LTD","isin":"INEA"},
      {"segment":"NSE_EQ","instrument_type":"ETF","instrument_key":"NSE_EQ|E","trading_symbol":"ETF","name":"ETF"},
      {"segment":"NSE_FO","instrument_type":"FUT","instrument_key":"NSE_FO|F","trading_symbol":"FUT"}
    ]
    susp=[{"instrument_key":"NSE_EQ|A"}]
    x=discover_all_equities(bod,susp)
    assert len(x)==1 and x[0]["trading_symbol"]=="AAA" and x[0]["is_suspended_snapshot"] is True
