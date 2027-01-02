"""Frequency-aware indicator calculations for Money Flow Radar."""
from __future__ import annotations
import sqlite3
from pathlib import Path
import numpy as np
import pandas as pd
import yaml

FREQUENCY_WINDOWS = {
    "daily": {"short": 5, "medium": 21, "long": 63, "year": 252, "three_year": 756},
    "weekly": {"short": 1, "medium": 4, "long": 13, "year": 52, "three_year": 156},
    "monthly": {"short": 1, "medium": 3, "long": 6, "year": 12, "three_year": 36},
    "quarterly": {"short": 1, "medium": 1, "long": 2, "year": 4, "three_year": 12},
}


def _change(series: pd.Series, periods: int, method: str) -> pd.Series:
    if method == "absolute":
        return series.diff(periods)
    if method == "percent":
        return series.pct_change(periods, fill_method=None) * 100.0
    raise ValueError(f"Unsupported change_method: {method}")


def calculate_series(df: pd.DataFrame, frequency: str, change_method: str) -> pd.DataFrame:
    """Calculate horizons in native observations, not generic calendar days."""
    if frequency not in FREQUENCY_WINDOWS:
        raise ValueError(f"Unsupported frequency {frequency!r}; choose {list(FREQUENCY_WINDOWS)}")
    w = FREQUENCY_WINDOWS[frequency]
    s = pd.to_numeric(df["value"], errors="coerce").sort_index()
    s = s[~s.index.duplicated(keep="last")].dropna()
    out = pd.DataFrame(index=s.index)
    out["value"] = s
    out["change_short"] = _change(s, w["short"], change_method)
    out["change_medium"] = _change(s, w["medium"], change_method)
    out["change_long"] = _change(s, w["long"], change_method)
    out["change_1y"] = _change(s, w["year"], change_method)
    out["acceleration_medium"] = out["change_medium"].diff(w["medium"])

    min_1y = max(2, int(w["year"] * 0.8))
    min_3y = max(4, int(w["three_year"] * 0.8))
    hist_1y = s.shift(1).rolling(w["year"], min_periods=min_1y)
    hist_3y = s.shift(1).rolling(w["three_year"], min_periods=min_3y)
    std_1y = hist_1y.std(ddof=1).replace(0, np.nan)
    std_3y = hist_3y.std(ddof=1).replace(0, np.nan)
    out["zscore_1y"] = (s - hist_1y.mean()) / std_1y
    out["zscore_3y"] = (s - hist_3y.mean()) / std_3y

    # Current value's empirical rank within its trailing native-frequency year.
    def rank_last(a: np.ndarray) -> float:
        a = a[np.isfinite(a)]
        if len(a) < min_1y:
            return np.nan
        return float(np.mean(a <= a[-1]) * 100.0)
    out["percentile_1y"] = s.rolling(w["year"], min_periods=min_1y).apply(rank_last, raw=True)
    return out


def _load_config(config_path):
    raw = yaml.safe_load(Path(config_path).read_text(encoding="utf-8"))
    return {x["series_id"]: x for x in raw["indicators"]}


def ensure_v2_table(con):
    con.execute("""CREATE TABLE IF NOT EXISTS derived_observations_v2 (
        series_id TEXT NOT NULL, observation_date TEXT NOT NULL, value REAL,
        change_short REAL, change_medium REAL, change_long REAL, change_1y REAL,
        acceleration_medium REAL, zscore_1y REAL, zscore_3y REAL,
        percentile_1y REAL, calculated_at TEXT NOT NULL,
        PRIMARY KEY(series_id, observation_date))""")
    con.execute("CREATE INDEX IF NOT EXISTS idx_derived_v2_date ON derived_observations_v2(observation_date)")


def calculate(db, config_path=None):
    db = Path(db)
    if config_path is None:
        config_path = Path(__file__).resolve().parents[1] / "config" / "indicators.yaml"
    configs = _load_config(config_path)
    now = pd.Timestamp.now(tz="UTC").isoformat()
    summary = {}
    with sqlite3.connect(db) as con:
        ensure_v2_table(con)
        ids = [r[0] for r in con.execute("SELECT DISTINCT series_id FROM observations ORDER BY series_id")]
        for sid in ids:
            cfg = configs.get(sid)
            if cfg is None:
                print(f"Skipping {sid}: no matching indicators.yaml entry")
                continue
            # Pick latest known vintage for each observation date in this snapshot.
            raw = pd.read_sql_query("""SELECT observation_date, value FROM (
                SELECT observation_date, value, ROW_NUMBER() OVER (
                    PARTITION BY observation_date
                    ORDER BY realtime_start DESC, retrieval_timestamp DESC) rn
                FROM observations WHERE series_id=?) WHERE rn=1 ORDER BY observation_date""", con, params=[sid])
            if raw.empty:
                summary[sid] = 0
                continue
            raw["observation_date"] = pd.to_datetime(raw["observation_date"], errors="coerce")
            raw["value"] = pd.to_numeric(raw["value"], errors="coerce")
            raw = raw.dropna(subset=["observation_date", "value"]).set_index("observation_date")
            result = calculate_series(raw, cfg["frequency"], cfg.get("change_method", "percent"))
            rows = []
            for dt, row in result.iterrows():
                vals = [None if pd.isna(row[c]) else float(row[c]) for c in result.columns]
                rows.append((sid, dt.strftime("%Y-%m-%d"), *vals, now))
            con.executemany("""INSERT INTO derived_observations_v2
                (series_id, observation_date, value, change_short, change_medium, change_long,
                 change_1y, acceleration_medium, zscore_1y, zscore_3y, percentile_1y, calculated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(series_id, observation_date) DO UPDATE SET
                value=excluded.value, change_short=excluded.change_short,
                change_medium=excluded.change_medium, change_long=excluded.change_long,
                change_1y=excluded.change_1y, acceleration_medium=excluded.acceleration_medium,
                zscore_1y=excluded.zscore_1y, zscore_3y=excluded.zscore_3y,
                percentile_1y=excluded.percentile_1y, calculated_at=excluded.calculated_at""", rows)
            summary[sid] = len(rows)
    return summary


def validate(db):
    issues = []
    with sqlite3.connect(db) as con:
        tables = {r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        if "observations" not in tables:
            return ["observations table does not exist"]
        if "derived_observations_v2" not in tables:
            return ["derived_observations_v2 does not exist; run calculation first"]
        bad = con.execute("SELECT COUNT(*) FROM derived_observations_v2 WHERE percentile_1y < 0 OR percentile_1y > 100").fetchone()[0]
        if bad:
            issues.append(f"{bad} percentile values outside [0, 100]")
        nulls = con.execute("SELECT COUNT(*) FROM derived_observations_v2 WHERE value IS NULL").fetchone()[0]
        if nulls:
            issues.append(f"{nulls} derived rows have NULL level")
    return issues
