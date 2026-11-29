"""Builds data/kaggle_upload/ (data + dictionary + README). Does NOT publish anything."""
import shutil, pandas as pd
from config import *
fl = pd.read_csv(DATA_RAW / "synthetic_flood_zone_hourly.csv")
D = {
 "timestamp": "Hour (local, naive), monsoon 15 Jun-30 Sep, 2019-2022 (synthetic calendar)",
 "station": "Virtual rainfall station id (5 stations: S_Central,S_East,S_North,S_West,S_South)",
 "rain_mm": "Synthetic rainfall in the hour ending at timestamp (mm)",
 "rain_lag1": "rain_mm one hour earlier, same station", "rain_lag2": "two hours earlier", "rain_lag3": "three hours earlier", "rain_lag6": "six hours earlier",
 "rain_sum3h": "Rainfall sum over last 3 h incl. current (mm)", "rain_sum6h": "last 6 h", "rain_sum12h": "last 12 h", "rain_sum24h": "last 24 h",
 "rain_max6h": "Max hourly rain over last 6 h (mm)", "api": "Antecedent precipitation index, exponential decay 0.97/h of past rain (mm)",
 "hour": "Hour of day 0-23", "doy": "Day of year", "target_rain_next1h": "TARGET (rain forecasting): rain_mm at next hour. Never use as input.",
 "zone": "Demonstration-zone label (a real Delhi locality name used only as a label; not an official administrative zone)", "lat": "Approximate illustrative latitude", "lon": "Approximate illustrative longitude",
 "elevation_m": "INVENTED zone elevation (m)", "drainage_mm_h": "INVENTED drainage capacity (mm/h)", "impervious": "INVENTED impervious fraction 0-1",
 "low_lying": "INVENTED low-lying flag 0/1", "zone_id": "Integer zone id 0-11",
 "depth_cm": "Synthetic latent inundation depth at timestamp (cm), produced by a rule + noise (see generate_data.py)",
 "flood_now": "1 if depth_cm >= 5 at timestamp (synthetic)", "flood_next1h": "TARGET (classification): flood_now at the next hour in the same zone",
 "year": "Calendar year", "data_origin": "Always 'SYNTHETIC EDUCATIONAL DATA'"}
miss = [c for c in fl.columns if c not in D]; assert not miss, miss
pd.DataFrame({"column": list(D), "description": list(D.values()), "dtype": [str(fl[c].dtype) if c in fl else "" for c in D]}).to_csv(KAGGLE / "data_dictionary.csv", index=False)
shutil.copy(DATA_RAW / "synthetic_flood_zone_hourly.csv", KAGGLE / "synthetic_flood_zone_hourly.csv")
shutil.copy(DATA_RAW / "synthetic_rainfall_hourly.csv", KAGGLE / "synthetic_rainfall_hourly.csv")
(KAGGLE / "README.md").write_text(f"""# Synthetic Delhi Zone Flood-Risk Dataset (educational)

**SYNTHETIC EDUCATIONAL DATA. It contains no real observations and must not be used to claim real Delhi flood-prediction accuracy.**

Created for CSE276 (LPU, Section K3P25OR, Group G1) - project "Heavy Rainfall Early Warning and Urban Inundation Prediction" (SIH26071, MoES).

- Generator: `src/generate_data.py`, `numpy.random.default_rng(42)` (fully reproducible; re-running gives byte-identical CSVs).
- `synthetic_rainfall_hourly.csv`: {len(pd.read_csv(DATA_RAW / 'synthetic_rainfall_hourly.csv')):,} station-hours (5 virtual stations).
- `synthetic_flood_zone_hourly.csv`: {len(fl):,} zone-hours (12 demonstration zones named after Delhi localities - not official administrative boundaries), {fl.flood_next1h.mean():.2%} positive `flood_next1h`.
- Zones are DEMONSTRATION ZONES, not official administrative boundaries. Names are real localities used as labels; coordinates are approximate; elevation, drainage, imperviousness are **invented**.
- Flood label comes from a documented rule + noise, so models learn that rule.
- Suggested split (by year, chronological): train 2019-2020, validation 2021, test 2022.
- Columns: see `data_dictionary.csv`.
- Licence: **TO BE CHOSEN BY THE PROJECT OWNERS BEFORE UPLOAD** (none asserted here).
- Kaggle URL: {KAGGLE_URL}
""", encoding="utf-8")
print("kaggle package ready:", sorted(p.name for p in KAGGLE.iterdir()))
