"""
Analyze one month of real NYC Yellow Taxi trips and produce publication-quality
figures + a printed summary of findings.

Pipeline:  load -> clean (this is most of the real work) -> engineer features
           -> five figures saved to figures/.

Run:
    python src/download_data.py     # fetch the raw parquet first
    python src/analyze.py
"""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # headless render to file
import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
FIGS = ROOT / "figures"
MONTH = "2024-01"

sns.set_theme(style="whitegrid", palette="crest")
plt.rcParams.update({"figure.dpi": 120, "savefig.bbox": "tight", "axes.titleweight": "bold"})

PAYMENT_LABELS = {1: "Credit card", 2: "Cash", 3: "No charge", 4: "Dispute", 5: "Unknown", 6: "Voided"}


def load() -> pd.DataFrame:
    path = DATA / f"yellow_tripdata_{MONTH}.parquet"
    if not path.exists():
        raise SystemExit(f"Missing {path}. Run `python src/download_data.py` first.")
    cols = [
        "tpep_pickup_datetime", "tpep_dropoff_datetime", "passenger_count",
        "trip_distance", "fare_amount", "tip_amount", "total_amount",
        "payment_type", "PULocationID",
    ]
    return pd.read_parquet(path, columns=cols)


def clean(df: pd.DataFrame) -> pd.DataFrame:
    """Real TLC data contains bad rows (stray dates, negative fares, 0-mile
    trips, GPS errors). We keep only physically plausible January-2024 trips."""
    start, end = pd.Timestamp(f"{MONTH}-01"), pd.Timestamp("2024-02-01")
    df = df.copy()
    df["duration_min"] = (
        df["tpep_dropoff_datetime"] - df["tpep_pickup_datetime"]
    ).dt.total_seconds() / 60

    n0 = len(df)
    keep = (
        df["tpep_pickup_datetime"].between(start, end)
        & df["trip_distance"].between(0.1, 100)
        & df["fare_amount"].between(0.01, 500)
        & (df["total_amount"] > 0)
        & df["passenger_count"].between(1, 6)
        & df["duration_min"].between(1, 180)
    )
    df = df[keep].copy()

    # engineered features
    df["speed_mph"] = df["trip_distance"] / (df["duration_min"] / 60)
    df = df[df["speed_mph"].between(1, 70)]  # drop remaining GPS nonsense
    df["hour"] = df["tpep_pickup_datetime"].dt.hour
    df["dow"] = df["tpep_pickup_datetime"].dt.day_name()
    df["tip_pct"] = (df["tip_amount"] / df["fare_amount"] * 100).clip(0, 100)
    df["payment"] = df["payment_type"].map(PAYMENT_LABELS)

    print(f"Cleaning kept {len(df):,} of {n0:,} rows ({len(df)/n0:.1%}); "
          f"dropped {n0-len(df):,} implausible trips.")
    return df


def fig_demand_heatmap(df: pd.DataFrame) -> None:
    order = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    pivot = (
        df.groupby(["dow", "hour"]).size().unstack(fill_value=0).reindex(order)
    )
    plt.figure(figsize=(12, 4.5))
    sns.heatmap(pivot, cmap="rocket_r", cbar_kws={"label": "trips"})
    plt.title("When New York rides — pickups by day of week and hour")
    plt.xlabel("hour of day"); plt.ylabel("")
    plt.savefig(FIGS / "demand_heatmap.png"); plt.close()


def fig_distributions(df: pd.DataFrame) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.2))
    sns.histplot(df["trip_distance"].clip(upper=15), bins=60, ax=axes[0], color="#2a9d8f")
    axes[0].set_title("Trip distance"); axes[0].set_xlabel("miles")
    sns.histplot(df["fare_amount"].clip(upper=80), bins=60, ax=axes[1], color="#264653")
    axes[1].set_title("Fare amount"); axes[1].set_xlabel("USD")
    fig.suptitle("Most trips are short and cheap — a long right tail of airport runs", weight="bold")
    plt.savefig(FIGS / "distributions.png"); plt.close()


def fig_tips(df: pd.DataFrame) -> None:
    card = df[df["payment_type"] == 1]
    by_hour = card.groupby("hour")["tip_pct"].mean()
    plt.figure(figsize=(11, 4.2))
    sns.lineplot(x=by_hour.index, y=by_hour.values, marker="o", color="#e76f51")
    plt.title("Card tips by hour of day (credit-card trips only)")
    plt.xlabel("hour of day"); plt.ylabel("average tip %"); plt.xticks(range(0, 24, 2))
    plt.savefig(FIGS / "tips_by_hour.png"); plt.close()


def fig_busiest_zones(df: pd.DataFrame) -> pd.Series:
    zones = pd.read_csv(DATA / "taxi_zone_lookup.csv")
    counts = (
        df["PULocationID"].value_counts().rename_axis("LocationID").reset_index(name="trips")
        .merge(zones, on="LocationID", how="left")
    )
    top = counts.head(10).sort_values("trips")
    plt.figure(figsize=(10, 5))
    sns.barplot(data=top, y="Zone", x="trips", hue="Zone", palette="crest", legend=False)
    plt.title("Top 10 pickup zones in NYC (Jan 2024)")
    plt.xlabel("trips"); plt.ylabel("")
    plt.savefig(FIGS / "busiest_zones.png"); plt.close()
    return top.iloc[::-1].set_index("Zone")["trips"]


def fig_speed(df: pd.DataFrame) -> pd.Series:
    by_hour = df.groupby("hour")["speed_mph"].mean()
    plt.figure(figsize=(11, 4.2))
    sns.lineplot(x=by_hour.index, y=by_hour.values, marker="o", color="#457b9d")
    plt.title("Average trip speed by hour — the 9am & 5pm crawl")
    plt.xlabel("hour of day"); plt.ylabel("avg speed (mph)"); plt.xticks(range(0, 24, 2))
    plt.savefig(FIGS / "speed_by_hour.png"); plt.close()
    return by_hour


def main() -> None:
    FIGS.mkdir(exist_ok=True)
    df = clean(load())

    fig_demand_heatmap(df)
    fig_distributions(df)
    fig_tips(df)
    top_zones = fig_busiest_zones(df)
    speed = fig_speed(df)

    # ---- printed findings (these go into the README) ------------------------
    card = df[df["payment_type"] == 1]
    print("\n=== KEY FINDINGS ===")
    print(f"Trips analyzed:        {len(df):,}")
    print(f"Median trip:           {df['trip_distance'].median():.1f} mi, "
          f"${df['fare_amount'].median():.2f} fare, {df['duration_min'].median():.0f} min")
    print(f"Cash vs card:          {(df['payment_type']==2).mean():.0%} cash / "
          f"{(df['payment_type']==1).mean():.0%} card")
    print(f"Avg card tip:          {card['tip_pct'].mean():.1f}%")
    print(f"Slowest hour:          {speed.idxmin()}:00 ({speed.min():.1f} mph)")
    print(f"Fastest hour:          {speed.idxmax()}:00 ({speed.max():.1f} mph)")
    print(f"Busiest pickup zone:   {top_zones.index[0]} ({top_zones.iloc[0]:,} trips)")
    print(f"\nSaved 5 figures to {FIGS}/")


if __name__ == "__main__":
    main()
