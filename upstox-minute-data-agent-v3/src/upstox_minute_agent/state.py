from pathlib import Path
import sqlite3
from datetime import datetime,timezone

SCHEMA="""
CREATE TABLE IF NOT EXISTS jobs(
 job_key TEXT PRIMARY KEY, kind TEXT NOT NULL, symbol TEXT, instrument_key TEXT,
 start_date TEXT, end_date TEXT, status TEXT NOT NULL, row_count INTEGER DEFAULT 0,
 attempts INTEGER DEFAULT 0, file_path TEXT, error TEXT, updated_at TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS idx_jobs_status ON jobs(status);
CREATE INDEX IF NOT EXISTS idx_jobs_kind ON jobs(kind);
"""

class StateDB:
    def __init__(self,path):
        self.path=Path(path); self.path.parent.mkdir(parents=True,exist_ok=True)
        with sqlite3.connect(self.path) as c: c.executescript(SCHEMA)
    def now(self): return datetime.now(timezone.utc).isoformat()
    def completed(self,key):
        with sqlite3.connect(self.path) as c:
            r=c.execute("SELECT status FROM jobs WHERE job_key=?",(key,)).fetchone()
        return bool(r and r[0]=="completed")
    def running(self,key,kind,symbol=None,instrument_key=None,start=None,end=None):
        with sqlite3.connect(self.path) as c:
            c.execute("""INSERT INTO jobs(job_key,kind,symbol,instrument_key,start_date,end_date,status,attempts,updated_at)
            VALUES(?,?,?,?,?,?,'running',1,?)
            ON CONFLICT(job_key) DO UPDATE SET status='running',attempts=jobs.attempts+1,error=NULL,updated_at=excluded.updated_at""",
            (key,kind,symbol,instrument_key,str(start) if start else None,str(end) if end else None,self.now()))
    def done(self,key,rows=0,path=None):
        with sqlite3.connect(self.path) as c:
            c.execute("UPDATE jobs SET status='completed',row_count=?,file_path=?,error=NULL,updated_at=? WHERE job_key=?",
                      (rows,str(path) if path else None,self.now(),key))
    def failed(self,key,error):
        with sqlite3.connect(self.path) as c:
            c.execute("UPDATE jobs SET status='failed',error=?,updated_at=? WHERE job_key=?",(str(error)[:2000],self.now(),key))
    def summary(self):
        with sqlite3.connect(self.path) as c:
            return c.execute("SELECT kind,status,COUNT(*),COALESCE(SUM(row_count),0) FROM jobs GROUP BY kind,status ORDER BY kind,status").fetchall()
