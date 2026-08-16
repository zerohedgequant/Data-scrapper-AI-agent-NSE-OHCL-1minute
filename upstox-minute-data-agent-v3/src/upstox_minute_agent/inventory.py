from pathlib import Path
import json

def inventory(data_root):
    root=Path(data_root)/"market"/"1min"/"NSE"
    files=list(root.glob("*/year=*/month=*/candles.parquet")) if root.exists() else []
    symbols=sorted({p.parts[-4] for p in files})
    rows=0; empty=0
    for p in files:
        m=p.parent/"manifest.json"
        if m.exists():
            x=json.loads(m.read_text()); rows+=int(x.get("row_count",0)); empty+=int(x.get("row_count",0)==0)
    return {"symbols_with_data_partitions":len(symbols),"monthly_partitions":len(files),
            "rows_from_manifests":rows,"empty_partitions":empty}
