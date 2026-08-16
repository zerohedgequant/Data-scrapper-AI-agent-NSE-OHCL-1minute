from datetime import datetime, timezone
import pandas as pd
from .exceptions import DataValidationError

def normalize_candles(candles, inst, snapshot_date):
    base=["timestamp","open","high","low","close","volume","open_interest"]
    if not candles:
        return pd.DataFrame(columns=[
          "timestamp","trading_symbol","instrument_name","isin","instrument_key","exchange_token",
          "exchange","segment","instrument_type","security_type","lot_size","tick_size",
          "open","high","low","close","volume","open_interest","is_suspended_snapshot",
          "source","interval","reference_snapshot_date","ingested_at_utc"
        ])
    if any(len(x)<7 for x in candles): raise DataValidationError("Candle row width < 7")
    df=pd.DataFrame([x[:7] for x in candles],columns=base)
    df["timestamp"]=pd.to_datetime(df["timestamp"],utc=True,errors="coerce").dt.tz_convert("Asia/Kolkata")
    if df["timestamp"].isna().any(): raise DataValidationError("Invalid timestamp")
    nums=["open","high","low","close","volume","open_interest"]
    for c in nums: df[c]=pd.to_numeric(df[c],errors="coerce")
    if df[nums].isna().any().any(): raise DataValidationError("Null/non-numeric values")
    if (df[["open","high","low","close"]]<=0).any().any(): raise DataValidationError("Non-positive price")
    if (df[["volume","open_interest"]]<0).any().any(): raise DataValidationError("Negative volume/OI")
    if (df["high"]<df[["open","close","low"]].max(axis=1)).any(): raise DataValidationError("Bad high")
    if (df["low"]>df[["open","close","high"]].min(axis=1)).any(): raise DataValidationError("Bad low")

    meta={
      "trading_symbol":inst.get("trading_symbol"),"instrument_name":inst.get("name"),
      "isin":inst.get("isin"),"instrument_key":inst.get("instrument_key"),
      "exchange_token":inst.get("exchange_token"),"exchange":inst.get("exchange"),
      "segment":inst.get("segment"),"instrument_type":inst.get("instrument_type"),
      "security_type":inst.get("security_type"),"lot_size":inst.get("lot_size"),
      "tick_size":inst.get("tick_size"),"is_suspended_snapshot":bool(inst.get("is_suspended_snapshot")),
      "source":"upstox","interval":"1minute","reference_snapshot_date":str(snapshot_date),
      "ingested_at_utc":datetime.now(timezone.utc).isoformat(),
    }
    for k,v in meta.items(): df[k]=v
    order=["timestamp","trading_symbol","instrument_name","isin","instrument_key","exchange_token",
      "exchange","segment","instrument_type","security_type","lot_size","tick_size",
      "open","high","low","close","volume","open_interest","is_suspended_snapshot",
      "source","interval","reference_snapshot_date","ingested_at_utc"]
    return df[order].drop_duplicates("timestamp",keep="last").sort_values("timestamp").reset_index(drop=True)
