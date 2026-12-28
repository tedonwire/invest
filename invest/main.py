import argparse, sqlite3, yaml
from pathlib import Path
from collectors.fred import FredClient, save
from indicators.transform import calculate

ROOT=Path(__file__).resolve().parent
DB=ROOT/"database/money_flow.db"

def init():
    with sqlite3.connect(DB) as c:
        c.executescript((ROOT/"database/schema.sql").read_text())

def run():
    init()
    inds=yaml.safe_load((ROOT/"config/indicators.yaml").read_text())["indicators"]
    api=FredClient()
    for ind in inds:
        print("Fetching",ind["series_id"],ind["name"])
        n=save(DB,ind,api.metadata(ind["series_id"]),api.observations(ind["series_id"]))
        print("  saved",n)
    calculate(DB)
    print("Database:",DB)

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--init",action="store_true")
    a=p.parse_args()
    if a.init: init(); print("Initialized:",DB)
    else: run()
