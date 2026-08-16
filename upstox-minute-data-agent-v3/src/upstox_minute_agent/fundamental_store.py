from datetime import datetime,timezone
from pathlib import Path
import json, os
import pandas as pd

class FundamentalStore:
    def __init__(self,root): self.root=Path(root)/"reference"/"fundamentals"

    def save_raw(self,inst,dataset,payload):
        d=self.root/inst["trading_symbol"]/dataset; d.mkdir(parents=True,exist_ok=True)
        f=d/"raw.json"; tmp=d/"raw.json.tmp"
        tmp.write_text(json.dumps(payload,indent=2,ensure_ascii=False),encoding="utf-8"); os.replace(tmp,f)
        meta={"trading_symbol":inst.get("trading_symbol"),"instrument_name":inst.get("name"),
              "isin":inst.get("isin"),"instrument_key":inst.get("instrument_key"),
              "dataset":dataset,"fetched_at_utc":datetime.now(timezone.utc).isoformat()}
        (d/"manifest.json").write_text(json.dumps(meta,indent=2))
        self._normalize_known(inst,dataset,payload,d)
        return f

    def _normalize_known(self,inst,dataset,payload,d):
        data=payload.get("data")
        rows=[]
        common={"trading_symbol":inst.get("trading_symbol"),"instrument_name":inst.get("name"),
                "isin":inst.get("isin"),"instrument_key":inst.get("instrument_key")}
        if dataset=="corporate_actions" and isinstance(data,list):
            for e in data:
                rows.append({**common,"action_type":e.get("name"),"effective_date":e.get("expiry_date"),
                  "amount":e.get("amount"),"ratio":e.get("ratio"),
                  "event_details_json":json.dumps(e.get("event_details") or [],ensure_ascii=False,sort_keys=True),
                  "raw_event_json":json.dumps(e,ensure_ascii=False,sort_keys=True)})
        elif dataset=="key_ratios" and isinstance(data,list):
            for x in data:
                rows.append({**common,"ratio":x.get("name"),"company_value":x.get("company_value"),
                             "sector_value":x.get("sector_value")})
        elif dataset=="share_holdings" and isinstance(data,list):
            for cat in data:
                for h in cat.get("history") or []:
                    rows.append({**common,"category":cat.get("category"),"period":h.get("period"),"value":h.get("value")})
        elif dataset=="competitors" and isinstance(data,list):
            for x in data:
                rows.append({**common,"competitor_instrument_key":x.get("instrument_key"),
                  "sector":x.get("sector"),"company_profile":x.get("company_profile"),
                  "raw_json":json.dumps(x,ensure_ascii=False,sort_keys=True)})
        elif dataset=="profile" and isinstance(data,dict):
            rows=[{**common,"sector":data.get("sector"),"company_profile":data.get("company_profile"),
                   "raw_json":json.dumps(data,ensure_ascii=False,sort_keys=True)}]
        else:
            # Financial statements are deeply nested. Preserve one normalized envelope row
            # plus the full raw JSON; the raw file remains the source of truth.
            if data is not None:
                rows=[{**common,"dataset":dataset,"data_json":json.dumps(data,ensure_ascii=False,sort_keys=True)}]
        if rows:
            pd.DataFrame(rows).to_parquet(d/"normalized.parquet",index=False,compression="zstd")
