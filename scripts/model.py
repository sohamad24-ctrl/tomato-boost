from pathlib import Path
import duckdb
from scripts.fetch import fetch


def model():
    fetch()
    db = duckdb.connect("data/warehouse.duckdb")
    db.execute("set threads=4")
    for name in ("orders", "ad_clicks", "ad_impressions", "campaigns", "calendar", "restaurants", "sessions"):
        db.execute(f"create or replace table {name} as select * from read_csv_auto('data/raw/{name}.csv')")
    db.execute(Path("sql/models.sql").read_text(encoding="utf8"))
    return db


if __name__ == "__main__":
    model().close()
