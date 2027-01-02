import argparse
import sqlite3
from pathlib import Path
import yaml
from collectors.fred import FredClient, save
from indicators.transform import calculate, validate

ROOT = Path(__file__).resolve().parent
DB = ROOT / "database" / "money_flow.db"
CONFIG = ROOT / "config" / "indicators.yaml"

def init():
    with sqlite3.connect(DB) as con:
        con.executescript((ROOT / "database" / "schema.sql").read_text(encoding="utf-8"))

def fetch():
    init()
    indicators = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))["indicators"]
    api = FredClient()
    for ind in indicators:
        sid = ind["series_id"]
        print(f"Fetching {sid} {ind['name']}")
        count = save(DB, ind, api.metadata(sid), api.observations(sid))
        print(f"  saved {count}")

def derive():
    summary = calculate(DB, CONFIG)
    total = sum(summary.values())
    print("Frequency-aware derived observations:")
    for sid, count in summary.items():
        print(f"  {sid}: {count}")
    print(f"Total: {total}")
    issues = validate(DB)
    if issues:
        print("Validation warnings:")
        for issue in issues:
            print(" -", issue)
    else:
        print("Validation: passed")

def run():
    fetch()
    derive()
    print("Database:", DB)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Money Flow Radar data pipeline")
    parser.add_argument("--init", action="store_true", help="Create database schema only")
    parser.add_argument("--derive-only", action="store_true", help="Recalculate indicators from existing raw observations")
    parser.add_argument("--validate", action="store_true", help="Validate existing derived observations")
    args = parser.parse_args()
    if args.init:
        init()
        print("Initialized:", DB)
    elif args.derive_only:
        derive()
    elif args.validate:
        issues = validate(DB)
        print("Validation:", "passed" if not issues else "\n".join(issues))
    else:
        run()
