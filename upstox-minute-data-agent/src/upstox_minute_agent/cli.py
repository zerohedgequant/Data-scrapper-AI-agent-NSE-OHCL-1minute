from __future__ import annotations

import argparse
from datetime import date
import logging
from pathlib import Path
import sys

from .agent import MinuteDataAgent
from .config import Settings
from .instruments import InstrumentMaster
from .state import StateDB


def parse_date(value: str) -> date:
    return date.fromisoformat(value)


def parse_symbols(csv_value: str | None, file_path: str | None) -> list[str]:
    symbols = []

    if csv_value:
        symbols.extend(x.strip().upper() for x in csv_value.split(",") if x.strip())

    if file_path:
        text = Path(file_path).read_text(encoding="utf-8")
        for line in text.splitlines():
            line = line.strip()
            if line and not line.startswith("#"):
                symbols.append(line.upper())

    # Stable de-duplication.
    return list(dict.fromkeys(symbols))


def build_parser():
    parser = argparse.ArgumentParser(
        prog="upstox-minute-agent",
        description="Autonomous Upstox V3 NSE 1-minute historical data agent.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    download = sub.add_parser("download", help="Download 1-minute candles.")
    download.add_argument("--symbols", help="Comma-separated NSE symbols.")
    download.add_argument("--symbols-file", help="Text file with one symbol per line.")
    download.add_argument("--start", required=True, type=parse_date)
    download.add_argument("--end", required=True, type=parse_date)
    download.add_argument("--refresh-master", action="store_true")
    download.add_argument("--force", action="store_true")

    sub.add_parser("refresh-master", help="Refresh Upstox NSE instrument master.")

    status = sub.add_parser("status", help="Show checkpoint summary.")
    status.add_argument("--failures", type=int, default=10)

    return parser


def setup_logging(level: str):
    logging.basicConfig(
        level=getattr(logging, level, logging.INFO),
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )


def main():
    parser = build_parser()
    args = parser.parse_args()
    settings = Settings.from_env()
    setup_logging(settings.log_level)

    if args.command == "refresh-master":
        master = InstrumentMaster(
            settings.instrument_cache,
            timeout_seconds=settings.timeout_seconds,
        )
        path = master.refresh()
        print(f"Instrument master saved: {path}")
        return

    if args.command == "status":
        state = StateDB(settings.state_db)
        rows = state.summary()
        if not rows:
            print("No jobs recorded yet.")
        else:
            print("STATUS\tJOBS\tROWS")
            for status_name, jobs, row_count in rows:
                print(f"{status_name}\t{jobs}\t{row_count}")

        failures = state.recent_failures(args.failures)
        if failures:
            print("\nRECENT FAILURES")
            for symbol, start, end, error, updated in failures:
                print(f"{symbol} {start}->{end} | {error} | {updated}")
        return

    if args.command == "download":
        symbols = parse_symbols(args.symbols, args.symbols_file)
        if not symbols:
            parser.error("Provide --symbols or --symbols-file.")

        if args.start > args.end:
            parser.error("--start must be <= --end")

        agent = MinuteDataAgent(settings)
        try:
            agent.run(
                symbols,
                args.start,
                args.end,
                refresh_master=args.refresh_master,
                force=args.force,
            )
        except KeyboardInterrupt:
            print("\nInterrupted. Rerun the same command to resume.", file=sys.stderr)
            raise SystemExit(130)
