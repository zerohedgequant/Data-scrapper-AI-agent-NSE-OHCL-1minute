from upstox_minute_agent.fundamentals import FundamentalsClient
class H: pass
def test_full_request_plan():
    f=FundamentalsClient(H())
    req=f.requests_for("full")
    names={x[0] for x in req}
    assert "corporate_actions" in names
    assert "balance_sheet_consolidated" in names
    assert "income_statement_standalone_quarterly" in names
    assert len(req)==13
