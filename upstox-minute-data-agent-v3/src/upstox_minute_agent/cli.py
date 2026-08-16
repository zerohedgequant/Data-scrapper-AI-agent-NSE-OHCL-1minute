from __future__ import annotations
import argparse,logging,json
from datetime import date
from .config import Settings
from .reference import ReferenceManager
from .universe import discover_all_equities,materialize_universe
from .agent import Agent
from .state import StateDB
from .inventory import inventory
from .catalog import build_catalog
from .doctor import run_doctor

def dt(x): return date.fromisoformat(x)

def parser():
    p=argparse.ArgumentParser(prog="upstox-minute-agent")
    s=p.add_subparsers(dest="cmd",required=True)

    s.add_parser("universe",help="Refresh and materialize all current NSE equities")

    x=s.add_parser("sync-all",help="Sync all current NSE equities")
    x.add_argument("--start",required=True,type=dt); x.add_argument("--end",required=True,type=dt)
    g=x.add_mutually_exclusive_group()
    g.add_argument("--corporate-actions",action="store_true")
    g.add_argument("--full-fundamentals",action="store_true")
    x.add_argument("--limit",type=int,help="Testing only: process first N discovered equities")
    x.add_argument("--force",action="store_true")

    y=s.add_parser("sync-symbols",help="Debug/small-universe mode")
    y.add_argument("--symbols",required=True,help="Comma-separated current NSE equity symbols")
    y.add_argument("--start",required=True,type=dt); y.add_argument("--end",required=True,type=dt)
    y.add_argument("--corporate-actions",action="store_true"); y.add_argument("--full-fundamentals",action="store_true")
    y.add_argument("--force",action="store_true")

    s.add_parser("status"); s.add_parser("inventory"); s.add_parser("catalog"); s.add_parser("doctor")
    return p

def setup(level):
    logging.basicConfig(level=getattr(logging,level,logging.INFO),
                        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s")

def refresh_universe(settings):
    bod,susp,snap=ReferenceManager(settings).refresh()
    rows=discover_all_equities(bod,susp)
    _,out,m=materialize_universe(rows,settings.data_root,snap)
    return rows,snap,out,m

def main():
    p=parser(); a=p.parse_args(); settings=Settings.from_env(); setup(settings.log_level)

    if a.cmd=="status":
        rows=StateDB(settings.state_db).summary()
        if not rows: print("No jobs recorded.")
        else:
            print("KIND\tSTATUS\tJOBS\tROWS")
            for r in rows: print("\t".join(map(str,r)))
        return
    if a.cmd=="inventory":
        print(json.dumps(inventory(settings.data_root),indent=2)); return
    if a.cmd=="catalog":
        db,views=build_catalog(settings.data_root); print(f"Catalog: {db}"); print("Views:",", ".join(views) or "none"); return
    if a.cmd=="doctor":
        checks=run_doctor(settings)
        for c in checks:
            print(("OK" if c["ok"] else "FAIL") + " | " + c["check"] + " | " + c["detail"])
        raise SystemExit(0 if all(c["ok"] for c in checks) else 2)

    rows,snap,out,m=refresh_universe(settings)
    print(f"Discovered {len(rows)} current NSE equities; snapshot: {out}")
    if a.cmd=="universe": return

    if a.start>a.end: p.error("--start must be <= --end")
    if a.cmd=="sync-symbols":
        wanted={x.strip().upper() for x in a.symbols.split(",") if x.strip()}
        instruments=[r for r in rows if r["trading_symbol"] in wanted]
        missing=sorted(wanted-{r["trading_symbol"] for r in instruments})
        if missing: print("Not found in current equity universe:",", ".join(missing))
    else:
        instruments=rows[:a.limit] if a.limit else rows

    print(f"Processing {len(instruments)} instruments")
    agent=Agent(settings)
    if getattr(a,"full_fundamentals",False):
        agent.sync_fundamentals(instruments,"full")
    elif getattr(a,"corporate_actions",False):
        agent.sync_fundamentals(instruments,"corporate_actions")
    agent.sync_market(instruments,a.start,a.end,snap,force=a.force)
