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


-- Frequency-aware derived indicators (v2). Legacy derived_observations is retained.
CREATE TABLE IF NOT EXISTS derived_observations_v2 (
 series_id TEXT NOT NULL, observation_date TEXT NOT NULL, value REAL,
 change_short REAL, change_medium REAL, change_long REAL, change_1y REAL,
 acceleration_medium REAL, zscore_1y REAL, zscore_3y REAL,
 percentile_1y REAL, calculated_at TEXT NOT NULL,
 PRIMARY KEY(series_id, observation_date)
);
CREATE INDEX IF NOT EXISTS idx_derived_v2_date
 ON derived_observations_v2(observation_date);
