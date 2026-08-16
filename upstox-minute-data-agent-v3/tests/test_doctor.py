from pathlib import Path
from types import SimpleNamespace
from upstox_minute_agent.doctor import run_doctor

def test_doctor_returns_named_checks():
    s = SimpleNamespace(access_token="x", data_root=Path("data"))
    checks = run_doctor(s)
    names = {c["check"] for c in checks}
    assert "access_token" in names
    assert "python_package:pandas" in names
