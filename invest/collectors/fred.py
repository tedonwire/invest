import os, sqlite3
from datetime import datetime, timezone
import requests
import streamlit as st

BASE="https://api.stlouisfed.org/fred"

class FredClient:
    def __init__(self):
        self.key = (
            os.getenv("FRED_API_KEY")
            or st.secrets.get("FRED_API_KEY", None)
        )
        
        if not self.key:
            raise RuntimeError(
                "FRED_API_KEY is missing. "
                "Please configure Streamlit Secrets."
            )

    def get(self, endpoint, params):
        r=requests.get(f"{BASE}/{endpoint}",
                       params={**params,"file_type":"json"},
                       headers={"Authorization":f"Bearer {self.key}"},
                       timeout=30)
        r.raise_for_status()
        return r.json()
    def metadata(self, sid):
        return self.get("series",{"series_id":sid})["seriess"][0]
    def observations(self,sid,start="2000-01-01"):
        return self.get("series/observations",{
            "series_id":sid,"observation_start":start,
            "sort_order":"asc","limit":100000
        })["observations"]

def save(db, ind, meta, obs):
    now=datetime.now(timezone.utc).isoformat()
    con=sqlite3.connect(db)
    con.execute("""INSERT OR REPLACE INTO series_metadata
    VALUES(?,?,?,?,?,?,?,?,?,?)""",
    (ind["series_id"],ind["id"],ind["name"],ind["source"],ind["category"],
     ind["importance"],meta.get("frequency"),ind["unit"],ind["direction"],
     meta.get("last_updated")))
    rows=[]
    for o in obs:
        rows.append((ind["series_id"],o["date"],o.get("realtime_start"),
                     o.get("realtime_end"),None if o["value"]=="." else float(o["value"]),now))
    con.executemany("""INSERT OR REPLACE INTO observations
    VALUES(?,?,?,?,?,?)""",rows)
    con.commit(); con.close()
    return len(rows)
