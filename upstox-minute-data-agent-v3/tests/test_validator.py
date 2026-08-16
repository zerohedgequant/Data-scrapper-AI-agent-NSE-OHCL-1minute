from datetime import date
from upstox_minute_agent.validator import normalize_candles
def test_identity_in_every_row():
    inst={"trading_symbol":"AAA","name":"AAA LIMITED","isin":"INEA","instrument_key":"NSE_EQ|INEA",
      "exchange_token":"1","exchange":"NSE","segment":"NSE_EQ","instrument_type":"EQ","security_type":"NORMAL",
      "lot_size":1,"tick_size":0.05,"is_suspended_snapshot":False}
    raw=[["2025-01-01T09:15:00+05:30",100,101,99,100.5,50,0]]
    d=normalize_candles(raw,inst,date(2025,1,1))
    assert d.loc[0,"trading_symbol"]=="AAA"
    assert d.loc[0,"instrument_name"]=="AAA LIMITED"
    assert d.loc[0,"isin"]=="INEA"
