"""Optional REAL-rainfall analysis. Runs only if a real hourly rainfall CSV is present:
   data/raw/real/delhi_hourly_rainfall.csv  with columns  timestamp, station, rain_mm
(e.g. produced by src/fetch_real_delhi_rainfall.py, or exported from an IMD / public source you are licensed to use).
Does: validation, EDA figure, monthly totals, heavy-rain exceedance, persistence-vs-HGB next-hour backtest (chronological 60/20/20).
Does NOT build flood labels: no matched recorded flood events -> no recorded-event validation is claimed.
Usage: python src/real_rain_analysis.py [path_to_csv]"""
import sys, json
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error
from config import *
import generate_data as gd

path = sys.argv[1] if len(sys.argv) > 1 else str(DATA_RAW / "real" / "delhi_hourly_rainfall.csv")
out_json = RESULTS / "real_rain_report.json"
if not __import__("os").path.exists(path):
    print("No real rainfall file at", path, "- skipped (see data/DATA_SOURCES.md)."); sys.exit(0)
r = pd.read_csv(path, parse_dates=["timestamp"]).sort_values(["station", "timestamp"]).reset_index(drop=True)
r["rain_mm"] = r.rain_mm.astype(float)
rep = {"file": str(path), "origin": "REAL / HISTORICAL data (as supplied by user; see data/DATA_SOURCES.md)", "rows": len(r), "stations": sorted(r.station.unique()),
       "start": str(r.timestamp.min()), "end": str(r.timestamp.max()), "missing": int(r.rain_mm.isna().sum()), "negative": int((r.rain_mm < 0).sum()),
       "duplicates": int(r.duplicated(["station", "timestamp"]).sum())}
r = r.dropna(subset=["rain_mm"]); r = r[r.rain_mm >= 0].drop_duplicates(["station", "timestamp"])
f = gd.add_rain_features(r[["timestamp", "station", "rain_mm"]]).dropna(subset=["rain_lag6", "target_rain_next1h"]).sort_values("timestamp").reset_index(drop=True)
n = len(f); tr, va, te = f.iloc[:int(.6 * n)], f.iloc[int(.6 * n):int(.8 * n)], f.iloc[int(.8 * n):]
FE = ["rain_mm", "rain_lag1", "rain_lag2", "rain_lag3", "rain_lag6", "rain_sum3h", "rain_sum6h", "rain_sum12h", "rain_sum24h", "rain_max6h", "api", "hour"]
m = HistGradientBoostingRegressor(max_iter=300, learning_rate=0.05, max_depth=4, random_state=SEED).fit(tr[FE], tr.target_rain_next1h)
rm = lambda a, b: float(np.sqrt(mean_squared_error(a, b)))
p = np.clip(m.predict(te[FE]), 0, None)
rep["backtest_test_split"] = {"persistence": {"MAE": mean_absolute_error(te.target_rain_next1h, te.rain_mm), "RMSE": rm(te.target_rain_next1h, te.rain_mm)},
                              "HGB": {"MAE": mean_absolute_error(te.target_rain_next1h, p), "RMSE": rm(te.target_rain_next1h, p)}, "n_test": len(te)}
q = float(tr.rain_sum3h.quantile(0.99)); rep["heavy_rain_3h_threshold_p99_train_mm"] = q
rep["heavy_rain_3h_exceedances_test"] = int((te.rain_sum3h >= q).sum())
rep["note"] = "Real-rainfall backtest only. No recorded flood events matched; no inundation accuracy is claimed. " + RECORDED_EVENT_LIMIT
fig, ax = plt.subplots(1, 2, figsize=(12, 4)); r.set_index("timestamp").groupby("station").rain_mm.resample("MS").sum().unstack(0).plot(ax=ax[0]); ax[0].set_title("Monthly rainfall (REAL/HISTORICAL data)")
r.rain_mm[r.rain_mm > 0].hist(bins=50, ax=ax[1]); ax[1].set_yscale("log"); ax[1].set_title("Wet-hour distribution")
plt.tight_layout(); plt.savefig(FIGS / "real_rain_eda.png", dpi=120); out_json.write_text(json.dumps(rep, indent=2)); print(json.dumps(rep, indent=1))
