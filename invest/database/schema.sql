CREATE TABLE IF NOT EXISTS series_metadata (
 series_id TEXT PRIMARY KEY, indicator_id TEXT, name TEXT, source TEXT,
 category TEXT, importance TEXT, frequency TEXT, unit TEXT, direction TEXT,
 updated_at TEXT
);
CREATE TABLE IF NOT EXISTS observations (
 series_id TEXT, observation_date TEXT, realtime_start TEXT, realtime_end TEXT,
 value REAL, retrieval_timestamp TEXT,
 PRIMARY KEY(series_id, observation_date, realtime_start, realtime_end)
);
CREATE INDEX IF NOT EXISTS idx_obs ON observations(series_id, observation_date);
CREATE TABLE IF NOT EXISTS derived_observations (
 series_id TEXT, observation_date TEXT, value REAL, wow REAL, mom REAL,
 three_month REAL, six_month REAL, yoy REAL, zscore_1y REAL, zscore_3y REAL,
 momentum_20d REAL, acceleration_20d REAL, calculated_at TEXT,
 PRIMARY KEY(series_id, observation_date)
);
