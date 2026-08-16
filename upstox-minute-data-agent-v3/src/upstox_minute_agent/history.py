from urllib.parse import quote
from .exceptions import PermanentAPIError

class HistoryClient:
    BASE = "https://api.upstox.com/v3/historical-candle"
    def __init__(self,http): self.http=http
    def one_minute(self,key,start,end):
        payload=self.http.get_json(f"{self.BASE}/{quote(key,safe='')}/minutes/1/{end}/{start}")
        if payload.get("status")!="success":
            raise PermanentAPIError(f"Unexpected history response: {payload}")
        return payload.get("data",{}).get("candles",[]) or []
