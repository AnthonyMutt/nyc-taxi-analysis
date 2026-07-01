"""
Interactive NYC Taxi dashboard.

Run locally:
    streamlit run app.py

The first run downloads the ~50 MB TLC Parquet (cached afterwards), cleans it,
and lets you filter 2.7M trips live by hour, day, and payment type.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent))
from src.analyze import clean, load  # reuse the exact same cleaning pipeline
from src.download_data import main as download_main

DATA = Path(__file__).resolve().parent / "data"
DAY_ORDER = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]

st.set_page_config(page_title="NYC Taxi Explorer", page_icon="🚕", layout="wide")


@st.cache_data(show_spinner="Loading & cleaning 2.7M trips…")
def get_data() -> pd.DataFrame:
    if not (DATA / "yellow_tripdata_2024-01.parquet").exists():
        download_main()  # fetch on first run (e.g. on Streamlit Cloud)
    return clean(load())


df = get_data()

st.title("🚕 NYC Yellow Taxi Explorer")
st.caption("Real NYC TLC trip records — January 2024. Filter the fleet and watch the charts update.")

# ---- sidebar filters --------------------------------------------------------
with st.sidebar:
    st.header("Filters")
    hours = st.slider("Pickup hour", 0, 23, (0, 23))
    days = st.multiselect("Day of week", DAY_ORDER, default=DAY_ORDER)
    pay = st.radio("Payment", ["All", "Credit card", "Cash"], horizontal=False)

mask = df["hour"].between(*hours) & df["dow"].isin(days)
if pay == "Credit card":
    mask &= df["payment_type"] == 1
elif pay == "Cash":
    mask &= df["payment_type"] == 2
view = df[mask]

# ---- KPI row ----------------------------------------------------------------
c1, c2, c3, c4 = st.columns(4)
c1.metric("Trips", f"{len(view):,}")
c2.metric("Median fare", f"${view['fare_amount'].median():.2f}")
card = view[view["payment_type"] == 1]
c3.metric("Avg card tip", f"{card['tip_pct'].mean():.1f}%" if len(card) else "—")
c4.metric("Avg speed", f"{view['speed_mph'].mean():.1f} mph")

st.divider()

# ---- charts -----------------------------------------------------------------
left, right = st.columns(2)

with left:
    st.subheader("Demand by day & hour")
    pivot = view.groupby(["dow", "hour"]).size().unstack(fill_value=0).reindex(DAY_ORDER)
    st.plotly_chart(
        px.imshow(pivot, aspect="auto", color_continuous_scale="Inferno",
                  labels=dict(x="hour", y="", color="trips")),
        use_container_width=True,
    )

    st.subheader("Trip distance")
    st.plotly_chart(
        px.histogram(view, x=view["trip_distance"].clip(upper=15), nbins=50,
                     labels={"x": "miles"}).update_layout(showlegend=False),
        use_container_width=True,
    )

with right:
    st.subheader("Average speed by hour")
    speed = view.groupby("hour")["speed_mph"].mean().reset_index()
    st.plotly_chart(px.line(speed, x="hour", y="speed_mph", markers=True),
                    use_container_width=True)

    st.subheader("Busiest pickup zones")
    zones = pd.read_csv(DATA / "taxi_zone_lookup.csv")
    top = (view["PULocationID"].value_counts().head(10)
           .rename_axis("LocationID").reset_index(name="trips")
           .merge(zones, on="LocationID", how="left"))
    st.plotly_chart(
        px.bar(top.sort_values("trips"), x="trips", y="Zone", orientation="h"),
        use_container_width=True,
    )

st.caption("Data: NYC Taxi & Limousine Commission (public). Built with Streamlit + Plotly.")
