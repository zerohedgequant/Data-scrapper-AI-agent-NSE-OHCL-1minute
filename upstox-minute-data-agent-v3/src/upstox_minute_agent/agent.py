from __future__ import annotations
import logging,time
from .http import AuthenticatedHTTP
from .history import HistoryClient
from .fundamentals import FundamentalsClient
from .fundamental_store import FundamentalStore
from .storage import CandleStore
from .state import StateDB
from .planner import DownloadJob,month_chunks
from .validator import normalize_candles
from .exceptions import AuthenticationError,RateLimitError,TransientAPIError,PermanentAPIError

log=logging.getLogger(__name__)

class Agent:
    def __init__(self,settings):
        self.s=settings
        http=AuthenticatedHTTP(settings.access_token,settings.timeout_seconds,settings.request_interval_seconds)
        self.history=HistoryClient(http); self.fund=FundamentalsClient(http)
        self.market=CandleStore(settings.data_root); self.fstore=FundamentalStore(settings.data_root)
        self.state=StateDB(settings.state_db)

    def _retry(self,fn,key,kind,inst,start=None,end=None):
        self.state.running(key,kind,inst.get("trading_symbol"),inst.get("instrument_key"),start,end)
        for attempt in range(1,self.s.max_retries+1):
            try:
                out=fn(); return out
            except AuthenticationError:
                self.state.failed(key,"authentication failed"); raise
            except RateLimitError as e:
                if attempt==self.s.max_retries: self.state.failed(key,e); raise
                time.sleep(e.retry_after or min(60,2**attempt))
            except TransientAPIError as e:
                if attempt==self.s.max_retries: self.state.failed(key,e); raise
                time.sleep(min(60,2**attempt))

    def sync_fundamentals(self,instruments,mode):
        for i,inst in enumerate(instruments,1):
            isin=inst.get("isin")
            if not isin:
                log.warning("NO ISIN %s; fundamentals skipped",inst.get("trading_symbol")); continue
            for dataset,endpoint,params in self.fund.requests_for(mode):
                key=f"fund|{isin}|{dataset}"
                if self.state.completed(key): continue
                try:
                    payload=self._retry(lambda:self.fund.get(isin,endpoint,params),key,"fundamentals",inst)
                    f=self.fstore.save_raw(inst,dataset,payload)
                    self.state.done(key,1,f)
                except PermanentAPIError as e:
                    self.state.failed(key,e)
                    log.warning("FUNDAMENTALS FAILED %s %s: %s",inst["trading_symbol"],dataset,e)
                log.info("FUND %d/%d %s %s",i,len(instruments),inst["trading_symbol"],dataset)

    def sync_market(self,instruments,start,end,snapshot_date,force=False):
        for i,inst in enumerate(instruments,1):
            for a,b in month_chunks(start,end):
                job=DownloadJob(inst["trading_symbol"],inst["instrument_key"],a,b)
                if not force and self.state.completed(job.job_key): continue
                try:
                    raw=self._retry(lambda:self.history.one_minute(job.instrument_key,a,b),
                                    job.job_key,"market_1m",inst,a,b)
                    df=normalize_candles(raw,inst,snapshot_date)
                    f,q=self.market.write(df,inst,a,b)
                    self.state.done(job.job_key,len(df),f)
                    log.info("MARKET %d/%d %s %s rows=%d gaps=%s",
                             i,len(instruments),inst["trading_symbol"],a.strftime("%Y-%m"),len(df),q.get("intraday_gaps_gt_1m"))
                except PermanentAPIError as e:
                    self.state.failed(job.job_key,e)
                    log.warning("MARKET FAILED %s %s: %s",inst["trading_symbol"],a.strftime("%Y-%m"),e)
