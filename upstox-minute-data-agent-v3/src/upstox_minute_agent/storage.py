from datetime import datetime, timezone, time
from pathlib import Path
import hashlib,json,os
import pandas as pd

class CandleStore:
    def __init__(self,root): self.root=Path(root)/"market"/"1min"/"NSE"
    def directory(self,symbol,start):
        return self.root/symbol/f"year={start.year:04d}"/f"month={start.month:02d}"
    def write(self,df,inst,start,end):
        d=self.directory(inst["trading_symbol"],start); d.mkdir(parents=True,exist_ok=True)
        f=d/"candles.parquet"; tmp=d/"candles.parquet.tmp"
        df.to_parquet(tmp,index=False,compression="zstd"); os.replace(tmp,f)
        q=self.quality(df)
        (d/"quality.json").write_text(json.dumps(q,indent=2))
        sha=hashlib.sha256(f.read_bytes()).hexdigest()
        m={
          "trading_symbol":inst.get("trading_symbol"),"instrument_name":inst.get("name"),
          "isin":inst.get("isin"),"instrument_key":inst.get("instrument_key"),
          "requested_start":str(start),"requested_end":str(end),
          "row_count":len(df),"sha256":sha,"source":"upstox",
          "api":"Historical Candle Data V3","interval":"1minute",
          "ingested_at_utc":datetime.now(timezone.utc).isoformat()
        }
        (d/"manifest.json").write_text(json.dumps(m,indent=2))
        return f,q
    def quality(self,df):
        if df.empty: return {"row_count":0,"first_timestamp":None,"last_timestamp":None,
          "trading_dates":0,"duplicate_timestamps":0,"intraday_gaps_gt_1m":0,
          "outside_regular_session_rows":0}
        tmp=df[["timestamp"]].copy(); tmp["d"]=tmp.timestamp.dt.date
        tmp["gap"]=tmp.groupby("d").timestamp.diff().dt.total_seconds()/60
        t=df.timestamp.dt.time
        regular=(t>=time(9,15))&(t<=time(15,30))
        return {"row_count":len(df),"first_timestamp":df.timestamp.min().isoformat(),
          "last_timestamp":df.timestamp.max().isoformat(),"trading_dates":df.timestamp.dt.date.nunique(),
          "duplicate_timestamps":int(df.timestamp.duplicated().sum()),
          "intraday_gaps_gt_1m":int((tmp.gap>1).sum()),"outside_regular_session_rows":int((~regular).sum())}
