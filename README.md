# 🚕 NYC Yellow Taxi — Trip Data Analysis

An analysis of **2.7 million real taxi trips** from New York City (January 2024),
using the official [NYC TLC open dataset](https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page).
The focus: take raw, messy, multi-million-row public data and turn it into a clean,
honest, visual story about how the city moves.

## 🔑 Key findings

| Question | Answer |
|----------|--------|
| Trips analyzed (after cleaning) | **2,710,850** (91.4% of the raw file) |
| Typical trip | **1.7 miles, $12.80, 12 minutes** |
| How people pay | **84% credit card**, 15% cash |
| Average card tip | **25.4%** |
| Slowest hour (traffic) | **5 PM — just 9.9 mph** |
| Fastest hour | **5 AM — 19.6 mph** |
| Busiest pickup zone | **JFK Airport** (135,355 trips) |

## 🕹️ Interactive dashboard

Beyond the static analysis, the repo ships a **Streamlit dashboard** ([`app.py`](app.py))
that lets you filter all 2.7M trips live — by hour, day of week, and payment type — and
watch the demand heatmap, speed curve, and busiest zones update in real time.

[![Open in Streamlit](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://share.streamlit.io/deploy?repository=AnthonyMutt/nyc-taxi-analysis&branch=main&mainModule=app.py)

```bash
streamlit run app.py     # after the setup steps below
```

## 📊 The story in five charts

**New York rides on a weekday-evening rhythm** — demand peaks Tuesday–Thursday
afternoons, with a distinct weekend late-night tail (people out past midnight Fri/Sat).

![Demand heatmap](figures/demand_heatmap.png)

**Most trips are short and cheap, with a long tail of airport runs.**

![Distributions](figures/distributions.png)

**Rush hour is real and measurable** — average trip speed collapses to ~10 mph at
5 PM and nearly doubles in the pre-dawn quiet.

![Speed by hour](figures/speed_by_hour.png)

**Late-night riders tip the most** — card tip percentage climbs in the small hours.

![Tips by hour](figures/tips_by_hour.png)

**The airports dominate pickups**, led by JFK and LaGuardia.

![Busiest zones](figures/busiest_zones.png)

## 🧹 The real work: cleaning

Raw TLC data is genuinely messy — it contains trips stamped in the year 2002,
negative fares, zero-mile rides, and GPS errors implying impossible speeds. The
pipeline keeps only physically plausible January-2024 trips:

- pickup timestamp within the month
- distance between 0.1 and 100 miles
- positive fare and total
- 1–6 passengers
- duration between 1 minute and 3 hours
- computed speed between 1 and 70 mph

This drops ~8.6% of rows and is reported transparently at runtime.

## 🛠️ Tech

`Python` · `pandas` · `pyarrow` (Parquet) · `matplotlib` · `seaborn` · `streamlit` · `plotly`

Skills shown: loading columnar Parquet at scale, defensive data cleaning, feature
engineering (trip duration, speed, tip %), joining reference tables (taxi zones),
and clear data visualization.

## ▶️ Reproduce it

```bash
python -m venv .venv
source .venv/Scripts/activate      # Windows (Git Bash); .venv/bin/activate on macOS/Linux
pip install -r requirements.txt

python src/download_data.py        # fetches the real ~50 MB Parquet from NYC TLC
python src/analyze.py              # cleans the data and writes 5 figures to figures/
```

> The raw data file is not committed (it's large and re-downloadable). The generated
> figures are committed so this README renders on GitHub.

## 📄 License

MIT — see [LICENSE](LICENSE).
