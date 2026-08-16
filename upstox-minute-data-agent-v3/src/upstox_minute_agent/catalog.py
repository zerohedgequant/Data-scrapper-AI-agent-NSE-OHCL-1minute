from pathlib import Path
import duckdb

def build_catalog(data_root,db_path=".catalog/research.duckdb"):
    data_root=Path(data_root); db_path=Path(db_path); db_path.parent.mkdir(parents=True,exist_ok=True)
    con=duckdb.connect(str(db_path))
    minute=list((data_root/"market"/"1min"/"NSE").glob("*/year=*/month=*/candles.parquet"))
    if minute:
        glob=str((data_root/"market"/"1min"/"NSE"/"*"/"year=*"/"month=*"/"candles.parquet").resolve())
        con.execute(f"CREATE OR REPLACE VIEW minute_bars AS SELECT * FROM read_parquet('{glob}', union_by_name=true)")
    actions=list((data_root/"reference"/"fundamentals").glob("*/corporate_actions/normalized.parquet"))
    if actions:
        glob=str((data_root/"reference"/"fundamentals"/"*"/"corporate_actions"/"normalized.parquet").resolve())
        con.execute(f"CREATE OR REPLACE VIEW corporate_actions AS SELECT * FROM read_parquet('{glob}', union_by_name=true)")
    unis=sorted((data_root/"reference"/"universe").glob("snapshot_date=*/all_nse_equities.parquet"))
    if unis:
        latest=str(unis[-1].resolve())
        con.execute(f"CREATE OR REPLACE VIEW universe_latest AS SELECT * FROM read_parquet('{latest}')")
    views=[r[0] for r in con.execute("SHOW TABLES").fetchall()]
    con.close()
    return db_path,views
