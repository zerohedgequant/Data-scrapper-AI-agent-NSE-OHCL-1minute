from urllib.parse import quote
from .exceptions import PermanentAPIError

class FundamentalsClient:
    BASE="https://api.upstox.com/v2/fundamentals"
    def __init__(self,http): self.http=http
    def get(self,isin,endpoint,params=None):
        p=self.http.get_json(f"{self.BASE}/{quote(isin,safe='')}/{endpoint}",params=params)
        if p.get("status")!="success": raise PermanentAPIError(f"Unexpected fundamentals response: {p}")
        return p

    def requests_for(self, mode="corporate_actions"):
        if mode=="corporate_actions":
            return [("corporate_actions","corporate-actions",None)]
        return [
          ("profile","profile",None),
          ("corporate_actions","corporate-actions",None),
          ("key_ratios","key-ratios",None),
          ("share_holdings","share-holdings",None),
          ("competitors","competitors",None),
          ("balance_sheet_consolidated","balance-sheet",{"type":"consolidated","fs":"true"}),
          ("balance_sheet_standalone","balance-sheet",{"type":"standalone","fs":"true"}),
          ("cash_flow_consolidated","cash-flow",{"type":"consolidated","fs":"true"}),
          ("cash_flow_standalone","cash-flow",{"type":"standalone","fs":"true"}),
          ("income_statement_consolidated_yearly","income-statement",{"type":"consolidated","time_period":"yearly","fs":"true"}),
          ("income_statement_consolidated_quarterly","income-statement",{"type":"consolidated","time_period":"quarterly","fs":"true"}),
          ("income_statement_standalone_yearly","income-statement",{"type":"standalone","time_period":"yearly","fs":"true"}),
          ("income_statement_standalone_quarterly","income-statement",{"type":"standalone","time_period":"quarterly","fs":"true"}),
        ]
