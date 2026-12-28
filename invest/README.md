# Money Flow Radar v1 — FRED Collector

This is the first real data-ingestion layer.

## Setup
1. Get a FRED API key.
2. Set `FRED_API_KEY`.
3. `pip install -r requirements.txt`
4. `python main.py`

Use `python main.py --init` to create only the SQLite schema.

The collector stores raw observations with observation date and FRED realtime period,
rather than overwriting history. It also calculates first-pass WoW, MoM, 3M, 6M, YoY,
1Y/3Y z-scores, 20-day momentum and acceleration.

The generic rolling windows are a prototype. Later we will make them frequency-aware
so monthly/weekly series are not treated like daily series.
