from dataclasses import dataclass
from pathlib import Path
import os

from dotenv import load_dotenv


@dataclass(frozen=True)
class Settings:
    access_token: str
    data_root: Path = Path("data")
    state_db: Path = Path(".state/agent.sqlite3")
    instrument_cache: Path = Path(".cache/NSE.json.gz")
    request_interval_seconds: float = 1.05
    max_retries: int = 5
    timeout_seconds: float = 30.0
    log_level: str = "INFO"

    @classmethod
    def from_env(cls) -> "Settings":
        load_dotenv()
        return cls(
            access_token=os.getenv("UPSTOX_ACCESS_TOKEN", "").strip(),
            data_root=Path(os.getenv("UPSTOX_DATA_ROOT", "data")),
            state_db=Path(os.getenv("UPSTOX_STATE_DB", ".state/agent.sqlite3")),
            instrument_cache=Path(
                os.getenv("UPSTOX_INSTRUMENT_CACHE", ".cache/NSE.json.gz")
            ),
            request_interval_seconds=float(
                os.getenv("UPSTOX_REQUEST_INTERVAL_SECONDS", "1.05")
            ),
            max_retries=int(os.getenv("UPSTOX_MAX_RETRIES", "5")),
            timeout_seconds=float(os.getenv("UPSTOX_TIMEOUT_SECONDS", "30")),
            log_level=os.getenv("LOG_LEVEL", "INFO").upper(),
        )
