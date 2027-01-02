# Money Flow Radar v2 — Frequency-aware Indicator Engine

This version retains the FRED raw-data collector and adds a native-frequency indicator engine. It does not yet calculate a composite Money Flow Score.

## Setup
1. Create a FRED API key and set `FRED_API_KEY`.
2. Install dependencies: `pip install -r requirements.txt`.
3. Run `python main.py` to fetch raw observations and calculate indicators.

## Commands
- `python main.py`: fetch FRED data, then calculate derived indicators.
- `python main.py --derive-only`: recalculate indicators from existing SQLite raw observations (no API call).
- `python main.py --validate`: validate the v2 derived table.
- `python main.py --init`: initialize the raw database schema.

## Frequency-aware horizons
Horizons are measured in native observations, not a shared daily window.

| Frequency | Short | Medium | Long | 1 year | 3 years |
|---|---:|---:|---:|---:|---:|
| Daily | 5 obs | 21 obs | 63 obs | 252 obs | 756 obs |
| Weekly | 1 obs | 4 obs | 13 obs | 52 obs | 156 obs |
| Monthly | 1 obs | 3 obs | 6 obs | 12 obs | 36 obs |
| Quarterly | 1 obs | 1 obs | 2 obs | 4 obs | 12 obs |

## Derived fields
- `value`: latest selected level.
- `change_short`, `change_medium`, `change_long`, `change_1y`: percent changes for level/quantity series; absolute changes for rates, spreads and VIX. Percent changes are expressed in percent units (e.g. 2.5 means +2.5%).
- `acceleration_medium`: change in medium-horizon change over another medium horizon.
- `zscore_1y`, `zscore_3y`: current level standardized against the preceding native-frequency rolling history; the current observation is excluded from the reference mean and standard deviation.
- `percentile_1y`: empirical percentile of the current level within its trailing native-frequency one-year window, including the current observation.

## Storage and vintage handling
Raw observations remain in `observations` and are not overwritten by the indicator engine. The engine writes to `derived_observations_v2`, leaving the legacy `derived_observations` table intact. If multiple vintages exist for one observation date, the latest available `realtime_start` / retrieval timestamp is selected for the current snapshot. This is not yet a full historical as-of backtest: vintage-date collection and point-in-time reconstruction remain future work.

## Important interpretation notes
- FRED daily series can contain missing business days/holidays; horizons count actual observations, not calendar days.
- `change_method` is configured per series in `config/indicators.yaml`. Rates and spreads use absolute changes to avoid misleading percentage changes from a percentage-point level.
- Rolling statistics can be null until sufficient history is available. Null values at the beginning of a series are expected.
- Frequency metadata and units should be checked against the current FRED series definitions before research use.
- This is a research data pipeline, not investment advice or a trading signal.

## Project scope
This ZIP is the CLI/data-engine project. It is not the separate Streamlit Cloud app entrypoint unless that app is updated to import this engine and deploy the matching files.
