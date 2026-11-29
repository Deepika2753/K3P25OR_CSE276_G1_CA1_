"""Independent re-computation of key results from saved files (does not import run_pipeline)."""
import json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / "src"))
import numpy as np, pandas as pd
from sklearn.metrics import f1_score, precision_score, recall_score
from config import *
import generate_data as gd, predict_utils as PU
M = json.loads((ROOT / "results/metrics.json").read_text()); out = []
def chk(name, ok, extra=""): out.append(ok); print(("PASS " if ok else "FAIL ") + name + (" — " + extra if extra else ""))

# 1 reproducibility (regenerate in memory with seed 42 and compare with the saved CSVs)
rng = np.random.default_rng(SEED); rain = gd.gen_rain(rng); flood = gd.gen_flood(rain, rng)
saved_r = pd.read_csv(DATA_RAW / "synthetic_rainfall_hourly.csv"); saved_f = pd.read_csv(DATA_RAW / "synthetic_flood_zone_hourly.csv")
chk("data generation reproducible (seed 42) - rainfall", np.allclose(rain.rain_mm.values, saved_r.rain_mm.values))
chk("data generation reproducible (seed 42) - flood table", len(flood) == len(saved_f) and np.allclose(flood.depth_cm.values, saved_f.depth_cm.values) and (flood.flood_next1h.astype(int).values == saved_f.flood_next1h.values).all())
# 2 schema
need = ["timestamp", "station", "rain_mm", "rain_lag1", "rain_sum3h", "api", "zone", "lat", "lon", "elevation_m", "drainage_mm_h", "impervious", "low_lying", "depth_cm", "flood_now", "flood_next1h", "year", "data_origin", "target_rain_next1h"]
chk("schema: required columns present, no NaN in them", all(c in saved_f.columns for c in need) and not saved_f[need].isna().any().any())
chk("schema: >=10,000 rows, 12 zones, 5 stations, binary label, synthetic origin tag", len(saved_f) >= 10000 and saved_f.zone.nunique() == 12 and saved_f.station.nunique() == 5 and set(saved_f.flood_next1h.unique()) <= {0, 1} and (saved_f.data_origin == "SYNTHETIC EDUCATIONAL DATA").all())
# 3 split sizes agree with metrics
fl = pd.read_csv(DATA_CLEAN / "flood_features.csv", parse_dates=["timestamp"]); tr, va, te = [fl[fl.year.isin(y)] for y in (TRAIN_YEARS, VAL_YEARS, TEST_YEARS)]
chk("split sizes and positives equal metrics.json", (len(tr), len(va), len(te), int(tr.flood_next1h.sum()), int(va.flood_next1h.sum()), int(te.flood_next1h.sum())) == tuple(M["split"][k] for k in ["train_rows", "val_rows", "test_rows", "train_pos", "val_pos", "test_pos"]))
# 4 models load; probabilities in [0,1]
FM, RM = PU.load_models(); X = te[FM["features"]].sample(2000, random_state=0)
p1, p2 = FM["logreg"].predict_proba(X)[:, 1], FM["random_forest"].predict_proba(X)[:, 1]
chk("models load; probabilities within [0,1]", 0 <= p1.min() and p1.max() <= 1 and 0 <= p2.min() and p2.max() <= 1)
# 5 risk thresholds
t = FM["thresholds"]["random_forest"]; L = lambda p: PU.level_of(p, t)
chk("risk-level boundaries", [L(0.49 * t), L(0.5 * t), L(0.99 * t), L(t), L(t + (1 - t) / 2 - 1e-9), L(t + (1 - t) / 2), L(1.0)] == ["LOW", "MODERATE", "MODERATE", "HIGH", "HIGH", "SEVERE", "SEVERE"])
tp = pd.read_csv(DATA_CLEAN / "test_predictions.csv", parse_dates=["timestamp"])
chk("stored alert levels equal level_of(p_rf)", (tp.p_rf.apply(L) == tp.alert_level).all())
# 6 baseline uses rainfall only and reproduces metrics
thr3 = FM["heavy_rain_3h_mm"]; yb = (te.rain_sum3h >= thr3).astype(int); b = M["baseline_threshold_alarm"]["test"]
chk("baseline = rain_sum3h >= threshold only; metrics reproduce", abs(precision_score(te.flood_next1h, yb) - b["precision"]) < 1e-12 and abs(recall_score(te.flood_next1h, yb) - b["recall"]) < 1e-12 and (tp.p_base.values == (tp.rain_sum3h >= thr3).astype(int).values).all())
# 7 thresholds chosen on VALIDATION, not test
def best_thr(y, p):
    g = np.unique(np.quantile(p, np.linspace(0.5, 0.9995, 400))); return float(g[int(np.argmax([f1_score(y, (p >= q).astype(int), zero_division=0) for q in g]))])
chk("RF decision threshold equals the validation-selected threshold", abs(best_thr(va.flood_next1h.values, FM["random_forest"].predict_proba(va[FM["features"]])[:, 1]) - t) < 1e-12)
fc = fl[fl.year.isin(VAL_YEARS)]; cands = np.unique(np.quantile(tr.rain_sum3h, [0.8, 0.9, 0.95, 0.97, 0.98, 0.99, 0.995, 0.997, 0.999]))
chk("heavy-rain threshold equals the validation-selected candidate", abs(max((f1_score(fc.flood_next1h, (fc.rain_sum3h >= c).astype(int)), c) for c in cands)[1] - thr3) < 1e-12)
# 8 zone IoU (independent)
d = tp.merge(te[["timestamp", "zone", "flood_now"]], on=["timestamp", "zone"]); d["pred"] = (d.p_rf >= t).astype(int)
inter = d[(d.pred == 1) & (d.flood_next1h == 1)].groupby("timestamp").size().reindex(d.timestamp.unique(), fill_value=0)
union = d[(d.pred == 1) | (d.flood_next1h == 1)].groupby("timestamp").size().reindex(d.timestamp.unique(), fill_value=0)
chk("pooled zone IoU recomputed independently", abs(inter.sum() / union.sum() - M["zone_iou"]["random_forest"]["pooled_IoU"]) < 1e-9, f"{inter.sum()/union.sum():.4f}")
# 9 lead time (independent implementation of the documented definition)
ev = []
for z, g in d.sort_values("timestamp").groupby("zone"):
    g = g.set_index("timestamp"); fn = g.flood_now; prev = None; last_end = None
    for t0 in fn.index[(fn == 1) & (fn.shift(1, fill_value=0) == 0)]:
        if last_end is not None and (t0 - last_end) <= pd.Timedelta(hours=2): continue
        after = fn.loc[t0:]; zeros = after[after == 0].index; last_end = zeros.min() if len(zeros) else fn.index[-1]; ev.append((z, t0))
leads = []
for z, t0 in ev:
    g = d[(d.zone == z) & (d.pred == 1) & (d.timestamp >= t0 - pd.Timedelta(hours=6)) & (d.timestamp <= t0 - pd.Timedelta(hours=1))]
    if len(g): leads.append((t0 - g.timestamp.min()) / pd.Timedelta(hours=1))
LT = M["lead_time"]["random_forest"]
chk("lead time / event detection recomputed independently", len(ev) == LT["n_events"] and len(leads) == LT["events_detected"] and abs(np.median(leads) - LT["lead_time_h_median"]) < 1e-9, f"{len(leads)}/{len(ev)} events, median {np.median(leads)} h")
# 10 time-series safety
r = pd.read_csv(DATA_CLEAN / "rainfall_features.csv", parse_dates=["timestamp"])
ok = True
for s_, g in r.sort_values("timestamp").groupby("station"):
    g = g.reset_index(drop=True); ok &= bool(((g.timestamp.diff().dropna() == pd.Timedelta(hours=1)) | (g.timestamp.diff().dropna() > pd.Timedelta(hours=1))).all())
chk("per-station chronological order in cleaned rainfall features", ok)
print("\nALL CORE-LOGIC TESTS PASSED" if all(out) else "\nCORE-LOGIC TEST FAILURES"); sys.exit(0 if all(out) else 1)
