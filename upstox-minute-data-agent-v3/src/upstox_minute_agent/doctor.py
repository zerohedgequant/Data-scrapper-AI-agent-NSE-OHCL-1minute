from __future__ import annotations
import importlib.util
from pathlib import Path

def run_doctor(settings):
    checks = []

    def add(name, ok, detail):
        checks.append({"check": name, "ok": bool(ok), "detail": detail})

    add(
        "access_token",
        bool(settings.access_token),
        "configured" if settings.access_token else "missing from .env",
    )

    for pkg in ("pandas", "pyarrow", "requests", "duckdb", "dotenv"):
        ok = importlib.util.find_spec(pkg) is not None
        add(f"python_package:{pkg}", ok, "installed" if ok else "missing")

    data_parent = settings.data_root.parent if settings.data_root.parent != Path("") else Path(".")
    add(
        "data_parent_exists",
        data_parent.exists(),
        str(data_parent.resolve()),
    )

    return checks
