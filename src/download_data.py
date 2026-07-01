"""
Download real NYC Yellow Taxi trip records + the official taxi-zone lookup.

Source: NYC Taxi & Limousine Commission (TLC) — public open data.
https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page

The trip file is a ~50 MB Parquet with several million rows, so it is NOT
committed to git (see .gitignore). Run this once to fetch it locally.
"""

from __future__ import annotations

import argparse
from pathlib import Path
from urllib.request import urlretrieve

TRIP_URL = "https://d37ci6vzurychx.cloudfront.net/trip-data/yellow_tripdata_{month}.parquet"
ZONES_URL = "https://d37ci6vzurychx.cloudfront.net/misc/taxi_zone_lookup.csv"
DATA = Path(__file__).resolve().parent.parent / "data"


def _download(url: str, dest: Path) -> None:
    if dest.exists():
        print(f"[skip] already have {dest.name} ({dest.stat().st_size/1e6:.1f} MB)")
        return
    print(f"[get]  downloading {url}")
    urlretrieve(url, dest)
    print(f"[ok]   saved {dest.name} ({dest.stat().st_size/1e6:.1f} MB)")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--month", default="2024-01", help="YYYY-MM of trip data")
    args = parser.parse_args()

    DATA.mkdir(parents=True, exist_ok=True)
    _download(TRIP_URL.format(month=args.month), DATA / f"yellow_tripdata_{args.month}.parquet")
    _download(ZONES_URL, DATA / "taxi_zone_lookup.csv")
    print("\nDone. Next: run the notebook in notebooks/ or src/analyze.py")


if __name__ == "__main__":
    main()
