import sqlite3
import pandas as pd

def calculate(db):
    con=sqlite3.connect(db)
    ids=pd.read_sql_query("SELECT DISTINCT series_id FROM observations",con)["series_id"]
    now=pd.Timestamp.utcnow().isoformat()
    for sid in ids:
        df=pd.read_sql_query("""SELECT observation_date,value FROM observations
        WHERE series_id=? ORDER BY observation_date""",con,params=[sid])
        if df.empty: continue
        df["observation_date"]=pd.to_datetime(df["observation_date"])
        df["value"]=pd.to_numeric(df["value"],errors="coerce")
        df=df.dropna().set_index("observation_date")
        o=pd.DataFrame(index=df.index)
        o["value"]=df.value
        o["wow"]=df.value.pct_change(5)
        o["mom"]=df.value.pct_change(21)
        o["three_month"]=df.value.pct_change(63)
        o["six_month"]=df.value.pct_change(126)
        o["yoy"]=df.value.pct_change(252)
        r=df.value.rolling(252)
        o["zscore_1y"]=(df.value-r.mean())/r.std()
        r=df.value.rolling(756)
        o["zscore_3y"]=(df.value-r.mean())/r.std()
        o["momentum_20d"]=df.value.pct_change(20)
        o["acceleration_20d"]=o["momentum_20d"].diff(20)
        rows=[]
        for idx,x in o.iterrows():
            rows.append((sid,idx.strftime("%Y-%m-%d"),*[
                None if pd.isna(x[c]) else float(x[c]) for c in o.columns
            ],now))
        con.executemany("""INSERT OR REPLACE INTO derived_observations
        VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)""",rows)
    con.commit(); con.close()
