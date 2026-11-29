"""End-to-end executable pipeline: validate -> features -> EDA -> forecast -> baselines
-> classifiers -> evaluation -> lead time -> zone IoU -> alerts -> map.
All numbers written to results/metrics.json come from this executed code.
Hybrid evaluation: real Open-Meteo rainfall/weather + synthetic educational inundation labels; NRSC real-event case study."""
import json, warnings, joblib
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.ensemble import HistGradientBoostingRegressor, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.inspection import permutation_importance
from sklearn.metrics import (mean_absolute_error, mean_squared_error, accuracy_score, precision_score,
                             recall_score, f1_score, roc_auc_score, average_precision_score, confusion_matrix)
from config import *
import generate_data as gd
warnings.filterwarnings("ignore")
plt.rcParams.update({"figure.facecolor": "#0e1117", "axes.facecolor": "#161b22", "axes.edgecolor": "#8b949e",
    "text.color": "#e6edf3", "axes.labelcolor": "#e6edf3", "xtick.color": "#e6edf3", "ytick.color": "#e6edf3",
    "axes.titlecolor": "#e6edf3", "grid.color": "#30363d", "savefig.facecolor": "#0e1117"})
M = {"data_note": SYNTH_LABEL, "seed": SEED}
RAIN_FEATS = ["rain_mm", "rain_lag1", "rain_lag2", "rain_lag3", "rain_lag6", "rain_sum3h", "rain_sum6h",
              "rain_sum12h", "rain_sum24h", "rain_max6h", "api", "hour"]
STATIC = ["elevation_m", "drainage_mm_h", "impervious", "low_lying"]
CLF_FEATS = RAIN_FEATS + ["rain_fc_next1h"] + STATIC

def split(df):
    return (df[df.year.isin(TRAIN_YEARS)], df[df.year.isin(VAL_YEARS)], df[df.year.isin(TEST_YEARS)])

def rmse(a, b): return float(np.sqrt(mean_squared_error(a, b)))

def cls_metrics(y, p, thr):
    yh = (p >= thr).astype(int); tn, fp, fn, tp = confusion_matrix(y, yh, labels=[0, 1]).ravel()
    return {"threshold": float(thr), "accuracy": accuracy_score(y, yh), "precision": precision_score(y, yh, zero_division=0),
            "recall": recall_score(y, yh), "f1": f1_score(y, yh), "roc_auc": roc_auc_score(y, p),
            "pr_auc": average_precision_score(y, p), "confusion_matrix": [[int(tn), int(fp)], [int(fn), int(tp)]]}

def best_thr(y, p):
    grid = np.unique(np.quantile(p, np.linspace(0.5, 0.9995, 400)))
    f = [f1_score(y, (p >= t).astype(int), zero_division=0) for t in grid]
    return float(grid[int(np.argmax(f))])

# ---------- 1-3 load REAL Open-Meteo rainfall/weather, validate, then derive educational flood labels
# Open-Meteo CSV contains three metadata/header lines followed by the hourly table.
om = pd.read_csv(DATA_RAW / "open_meteo_delhi_2021_2025.csv", skiprows=3, parse_dates=["time"])
om = om.rename(columns={"time": "timestamp", "precipitation (mm)": "rain_mm",
                        "temperature_2m (°C)": "temperature_2m_c",
                        "relative_humidity_2m (%)": "relative_humidity_2m_pct",
                        "surface_pressure (hPa)": "surface_pressure_hpa"})
om = om[["timestamp", "rain_mm", "temperature_2m_c", "relative_humidity_2m_pct", "surface_pressure_hpa"]].copy()
om = om.sort_values("timestamp").drop_duplicates("timestamp").reset_index(drop=True)
# Model on Delhi monsoon months (Jun-Sep), matching the original project season design and covering the July 2023 NRSC events.
om = om[om.timestamp.dt.month.isin([6, 7, 8, 9])].reset_index(drop=True)
# One real Open-Meteo grid-point series is reused as a regional rainfall driver for the five virtual station labels.
# This is a DERIVED replication, not five independent observations.
rain = pd.concat([om.assign(station=st) for st in STATIONS], ignore_index=True)
rain["data_origin"] = "REAL Open-Meteo rainfall/weather; regional series replicated across virtual station labels"
rain.to_csv(DATA_RAW / "real_rainfall_hourly.csv", index=False)
flood = gd.gen_flood(rain, np.random.default_rng(SEED))
flood["flood_next1h"] = flood.flood_next1h.astype(int)
flood["data_origin"] = "SYNTHETIC/DERIVED inundation label driven by REAL Open-Meteo rainfall"
flood.to_csv(DATA_RAW / "hybrid_flood_zone_hourly.csv", index=False)
val = {"rain_rows": len(rain), "flood_rows": len(flood), "rain_nan": int(rain.rain_mm.isna().sum()),
       "rain_negative": int((rain.rain_mm < 0).sum()), "rain_dupe_station_ts": int(rain.duplicated(["station", "timestamp"]).sum()),
       "flood_dupe_zone_ts": int(flood.duplicated(["zone_id", "timestamp"]).sum()),
       "sorted_per_station": bool(rain.groupby("station").timestamp.apply(lambda s: s.is_monotonic_increasing).all()),
       "flood_nan_cols": [c for c in flood.columns if flood[c].isna().any()]}
assert val["rain_nan"] == 0 and val["rain_negative"] == 0 and val["rain_dupe_station_ts"] == 0 and val["flood_dupe_zone_ts"] == 0
M["validation"] = val
rain = rain.sort_values(["station", "timestamp"]).reset_index(drop=True)
# ---------- 4 features (per station, past-only) ; rebuild for the rainfall forecaster table
rf = gd.add_rain_features(rain[["timestamp", "station", "rain_mm"]])
rf["year"] = rf.timestamp.dt.year
rf = rf.dropna(subset=["rain_lag6", "target_rain_next1h"]).reset_index(drop=True)
rf.to_csv(DATA_CLEAN / "rainfall_features.csv", index=False)

# ---------- 5 EDA
fig, ax = plt.subplots(2, 2, figsize=(13, 8))
rain.rain_mm[rain.rain_mm > 0].hist(bins=60, ax=ax[0, 0], color="#58a6ff"); ax[0, 0].set_yscale("log"); ax[0, 0].set_title("Wet-hour rainfall distribution (log count) [REAL Open-Meteo]"); ax[0, 0].set_xlabel("mm/h")
rain.groupby(rain.timestamp.dt.hour).rain_mm.mean().plot(ax=ax[0, 1], color="#f0883e"); ax[0, 1].set_title("Mean rainfall by hour of day [REAL Open-Meteo]"); ax[0, 1].set_xlabel("hour")
fz = flood.groupby("zone").flood_next1h.mean().sort_values() * 100
fz.plot.barh(ax=ax[1, 0], color="#f85149"); ax[1, 0].set_title("Derived inundation-hour rate by zone [%]")
flood.groupby("year").flood_next1h.sum().plot.bar(ax=ax[1, 1], color="#3fb950"); ax[1, 1].set_title("Derived inundation-hours by year")
plt.tight_layout(); plt.savefig(FIGS / "eda_overview.png", dpi=120); plt.close()
num = flood[RAIN_FEATS + STATIC + ["depth_cm", "flood_next1h"]].corr()
fig, ax = plt.subplots(figsize=(10, 8)); im = ax.imshow(num, cmap="coolwarm", vmin=-1, vmax=1)
ax.set_xticks(range(len(num))); ax.set_xticklabels(num.columns, rotation=90); ax.set_yticks(range(len(num))); ax.set_yticklabels(num.columns)
plt.colorbar(im); ax.set_title("Correlation matrix [hybrid: real rainfall + derived labels]"); plt.tight_layout(); plt.savefig(FIGS / "eda_correlation.png", dpi=120); plt.close()
M["eda"] = {"flood_rate_overall": float(flood.flood_next1h.mean()), "flood_hours_by_year": {int(k): int(v) for k, v in flood.groupby("year").flood_next1h.sum().items()},
            "flood_hours_by_zone": {k: int(v) for k, v in flood.groupby("zone").flood_next1h.sum().items()}}

# ---------- 6-8 rainfall forecast
tr, va, te = split(rf)
def pers(d): return d.rain_mm.values
M["rain_forecast"] = {"persistence": {s: {"MAE": mean_absolute_error(d.target_rain_next1h, pers(d)), "RMSE": rmse(d.target_rain_next1h, pers(d))}
                      for s, d in (("val", va), ("test", te))}}
best, bestp = None, None
for lr, depth in [(0.05, 4), (0.05, 6), (0.1, 6), (0.1, 8)]:
    m = HistGradientBoostingRegressor(learning_rate=lr, max_depth=depth, max_iter=300, random_state=SEED).fit(tr[RAIN_FEATS], tr.target_rain_next1h)
    e = mean_absolute_error(va.target_rain_next1h, np.clip(m.predict(va[RAIN_FEATS]), 0, None))
    if best is None or e < best[0]: best, bestp, bm = (e, (lr, depth)), (lr, depth), m
rain_model = bm
M["rain_forecast"]["model"] = "HistGradientBoostingRegressor"; M["rain_forecast"]["selected_params(lr,max_depth) by val MAE"] = bestp
for s, d in (("val", va), ("test", te)):
    p = np.clip(rain_model.predict(d[RAIN_FEATS]), 0, None); y = d.target_rain_next1h
    M["rain_forecast"][s] = {"MAE": mean_absolute_error(y, p), "RMSE": rmse(y, p),
        "MAE_wet_hours_only": mean_absolute_error(y[y > 0], p[y > 0]), "RMSE_wet_hours_only": rmse(y[y > 0], p[y > 0])}
joblib.dump({"model": rain_model, "features": RAIN_FEATS}, MODELS / "rain_forecaster.joblib")
# forecast feature for the classifier: OUT-OF-FOLD for train years (no in-sample leakage)
rf["rain_fc_next1h"] = np.nan
for yr in TRAIN_YEARS:
    other = rf[rf.year.isin([y for y in TRAIN_YEARS if y != yr])]
    m = HistGradientBoostingRegressor(learning_rate=bestp[0], max_depth=bestp[1], max_iter=300, random_state=SEED).fit(other[RAIN_FEATS], other.target_rain_next1h)
    rf.loc[rf.year == yr, "rain_fc_next1h"] = np.clip(m.predict(rf.loc[rf.year == yr, RAIN_FEATS]), 0, None)
nt = ~rf.year.isin(TRAIN_YEARS)
rf.loc[nt, "rain_fc_next1h"] = np.clip(rain_model.predict(rf.loc[nt, RAIN_FEATS]), 0, None)
fl = flood.drop(columns=["rain_fc_next1h"], errors="ignore").merge(rf[["station", "timestamp", "rain_fc_next1h"]], on=["station", "timestamp"], how="inner")
fl = fl.sort_values(["zone_id", "timestamp"]).reset_index(drop=True)
fl.to_csv(DATA_CLEAN / "flood_features.csv", index=False)
ftr, fva, fte = split(fl)
ytr, yva, yte = ftr.flood_next1h, fva.flood_next1h, fte.flood_next1h
M["split"] = {"train_rows": len(ftr), "val_rows": len(fva), "test_rows": len(fte), "train_pos": int(ytr.sum()), "val_pos": int(yva.sum()), "test_pos": int(yte.sum()),
              "train_years": TRAIN_YEARS, "val_years": VAL_YEARS, "test_years": TEST_YEARS}

# ---------- 9-10 heavy-rainfall threshold + mandatory baseline
cands = np.unique(np.quantile(ftr.rain_sum3h, [0.8, 0.9, 0.95, 0.97, 0.98, 0.99, 0.995, 0.997, 0.999]))
sc = [(f1_score(yva, (fva.rain_sum3h >= c).astype(int)), c) for c in cands]
thr3 = float(max(sc)[1])
M["heavy_rain_threshold"] = {"rule": "alarm if 3-hour accumulated rainfall >= threshold", "selected_mm_3h": thr3,
    "selection": "max F1 on VALIDATION set over candidate quantiles of TRAIN 3h rainfall",
    "documented_reference": "IMD classes 'heavy rain' as 64.5-115.5 mm in 24 h (reference only; hourly threshold above is data-selected)"}
def base_pred(d): return (d.rain_sum3h >= thr3).astype(float).values
M["baseline_threshold_alarm"] = {"val": cls_metrics(yva, fva.rain_sum3h.values, thr3), "test": cls_metrics(yte, fte.rain_sum3h.values, thr3)}
M["baseline_imd24h_reference"] = cls_metrics(yte, fte.rain_sum24h.values, 64.5)

# ---------- 11-13 classifiers
lr = make_pipeline(StandardScaler(), LogisticRegression(class_weight="balanced", max_iter=2000, random_state=SEED)).fit(ftr[CLF_FEATS], ytr)
rfc = RandomForestClassifier(n_estimators=150, min_samples_leaf=3, class_weight="balanced_subsample", n_jobs=-1, random_state=SEED).fit(ftr[CLF_FEATS], ytr)
pv = {"logreg": lr.predict_proba(fva[CLF_FEATS])[:, 1], "random_forest": rfc.predict_proba(fva[CLF_FEATS])[:, 1]}
pt = {"logreg": lr.predict_proba(fte[CLF_FEATS])[:, 1], "random_forest": rfc.predict_proba(fte[CLF_FEATS])[:, 1]}
thr = {k: best_thr(yva.values, v) for k, v in pv.items()}
M["classifiers"] = {k: {"val": cls_metrics(yva, pv[k], thr[k]), "test": cls_metrics(yte, pt[k], thr[k])} for k in pv}
M["classifier_decision_threshold_selection"] = "probability threshold maximising F1 on VALIDATION"
joblib.dump({"logreg": lr, "random_forest": rfc, "features": CLF_FEATS, "thresholds": thr, "heavy_rain_3h_mm": thr3}, MODELS / "flood_models.joblib")
fig, ax = plt.subplots(1, 3, figsize=(14, 4))
for a, (n, cm) in zip(ax, [("Threshold baseline", M["baseline_threshold_alarm"]["test"]["confusion_matrix"]),
                           ("Logistic Regression", M["classifiers"]["logreg"]["test"]["confusion_matrix"]),
                           ("Random Forest", M["classifiers"]["random_forest"]["test"]["confusion_matrix"])]):
    a.imshow(cm, cmap="magma"); a.set_title(n + "\n(test, HYBRID)"); a.set_xticks([0, 1]); a.set_yticks([0, 1]); a.set_xlabel("Predicted"); a.set_ylabel("Actual")
    for i in range(2):
        for j in range(2): a.text(j, i, cm[i][j], ha="center", va="center", color="white", fontsize=13)
plt.tight_layout(); plt.savefig(FIGS / "confusion_matrices.png", dpi=120); plt.close()

# ---------- 14 FP / FN analysis (test, RF)
d = fte.copy(); d["p_rf"] = pt["random_forest"]; d["p_lr"] = pt["logreg"]; d["pred_rf"] = (d.p_rf >= thr["random_forest"]).astype(int)
d["p_base"] = base_pred(d).astype(int)
d["outcome"] = np.select([(d.pred_rf == 1) & (d.flood_next1h == 1), (d.pred_rf == 1) & (d.flood_next1h == 0), (d.pred_rf == 0) & (d.flood_next1h == 1)], ["TP", "FP", "FN"], "TN")
an = d.groupby("outcome")[["rain_mm", "rain_sum3h", "rain_sum24h", "api", "rain_fc_next1h", "depth_cm", "drainage_mm_h"]].mean().round(3)
an.to_csv(RESULTS / "fp_fn_outcome_profile.csv")
zfp = d.pivot_table(index="zone", columns="outcome", values="flood_next1h", aggfunc="size", fill_value=0)
zfp.to_csv(RESULTS / "fp_fn_by_zone.csv")
fn = d[d.outcome == "FN"]
M["fp_fn_analysis"] = {"counts": d.outcome.value_counts().to_dict(),
    "FN_mean_current_depth_cm": float(fn.depth_cm.mean()) if len(fn) else None,
    "FN_share_with_zero_current_rain": float((fn.rain_mm == 0).mean()) if len(fn) else None,
    "FN_mean_rain_sum3h": float(fn.rain_sum3h.mean()) if len(fn) else None,
    "TP_mean_rain_sum3h": float(d[d.outcome == "TP"].rain_sum3h.mean()),
    "FP_mean_rain_sum3h": float(d[d.outcome == "FP"].rain_sum3h.mean()) if (d.outcome == "FP").any() else None,
    "note": "See results/fp_fn_outcome_profile.csv and fp_fn_by_zone.csv"}

# ---------- 15 feature importance
imp = pd.DataFrame({"feature": CLF_FEATS, "rf_impurity_importance": rfc.feature_importances_})
sub = fva.sample(min(5000, len(fva)), random_state=SEED)
pi = permutation_importance(rfc, sub[CLF_FEATS], sub.flood_next1h, scoring="average_precision", n_repeats=3, random_state=SEED, n_jobs=-1)
imp["permutation_importance_valAP"] = pi.importances_mean
imp = imp.sort_values("rf_impurity_importance", ascending=False); imp.to_csv(RESULTS / "feature_importance.csv", index=False)
fig, ax = plt.subplots(figsize=(8, 5)); imp.iloc[::-1].plot.barh(x="feature", y="rf_impurity_importance", ax=ax, color="#58a6ff", legend=False)
ax.set_title("Random Forest feature importance [hybrid evaluation]"); plt.tight_layout(); plt.savefig(FIGS / "rf_feature_importance.png", dpi=120); plt.close()
M["feature_importance_top5"] = imp.head(5)[["feature", "rf_impurity_importance"]].round(4).to_dict("records")

# ---------- 19 graded alerts
t = thr["random_forest"]
def level(p, t=t):
    return np.select([p < 0.5 * t, p < t, p < t + (1 - t) / 2], ["LOW", "MODERATE", "HIGH"], "SEVERE")
M["alert_levels"] = {"rule": "LOW p<0.5*t ; MODERATE 0.5t<=p<t ; HIGH t<=p<t+(1-t)/2 ; SEVERE above; t = validation-selected RF threshold",
                     "t": t, "test_distribution": pd.Series(level(d.p_rf.values)).value_counts().to_dict()}
d["alert_level"] = level(d.p_rf.values)
M["alert_levels"]["test_flood_rate_by_level"] = d.groupby("alert_level").flood_next1h.mean().round(4).to_dict()
d[["timestamp","zone_id","zone","lat","lon","station","rain_mm","rain_sum3h","rain_fc_next1h","p_lr","p_rf","pred_rf","p_base","flood_next1h","alert_level"]].assign(data_origin="MODEL PREDICTIONS using REAL Open-Meteo rainfall + synthetic/derived inundation labels (test period)").to_csv(DATA_CLEAN / "test_predictions.csv", index=False)

# ---------- 17 zone-level IoU (per hour across 12 zones; pooled; per zone)
def zone_iou(df, pcol):
    P = df.pivot(index="timestamp", columns="zone_id", values=pcol); A = df.pivot(index="timestamp", columns="zone_id", values="flood_next1h")
    P = P.groupby(level=0).max(); A = A.groupby(level=0).max()  # stations share timestamps; zones unique
    inter = ((P == 1) & (A == 1)).sum(1); union = ((P == 1) | (A == 1)).sum(1)
    m = union > 0
    perzone = (((P == 1) & (A == 1)).sum() / ((P == 1) | (A == 1)).sum().replace(0, np.nan))
    return {"mean_hourly_IoU_over_hours_with_any_flood_or_alert": float((inter[m] / union[m]).mean()), "pooled_IoU": float(inter.sum() / union.sum()),
            "n_hours_in_mean": int(m.sum()), "per_zone_IoU": {int(k): (None if pd.isna(v) else float(v)) for k, v in perzone.items()}}
d["pred_lr"] = (d.p_lr >= thr["logreg"]).astype(int)
M["zone_iou"] = {"threshold_baseline": zone_iou(d, "p_base"), "logreg": zone_iou(d, "pred_lr"), "random_forest": zone_iou(d, "pred_rf")}
zn = d[["zone_id", "zone"]].drop_duplicates().set_index("zone_id").zone
M["zone_iou"]["zone_names"] = {int(k): v for k, v in zn.items()}

# ---------- 18 alert lead time + event-level precision/recall
def events(df):
    ev = []
    for zid, g in df.sort_values("timestamp").groupby("zone_id"):
        s = g.set_index("timestamp").flood_now
        on = s[(s == 1) & (s.shift(1, fill_value=0) == 0)].index
        end_prev = None
        for t0 in on:
            if end_prev is not None and (t0 - end_prev) <= pd.Timedelta(hours=2): continue  # merge close episodes
            seg = s.loc[t0:]; run_end = seg[seg == 0].index.min()
            ev.append((zid, t0, run_end if pd.notna(run_end) else s.index[-1])); end_prev = ev[-1][2]
    return ev
def lead_eval(df, pcol, WINDOW=6):
    ev = events(df); leads = []; det = 0
    for zid, t0, t1 in ev:
        g = df[(df.zone_id == zid) & (df.timestamp >= t0 - pd.Timedelta(hours=WINDOW)) & (df.timestamp <= t0 - pd.Timedelta(hours=1)) & (df[pcol] == 1)]
        if len(g): det += 1; leads.append(float((t0 - g.timestamp.min()) / pd.Timedelta(hours=1)))
    # alert-episode precision: alert rows (per zone) not within [t0-WINDOW, t1] of any event of that zone
    a = df[df[pcol] == 1]; ok = 0
    for r in a.itertuples():
        if any(r.zone_id == z and (t0 - pd.Timedelta(hours=WINDOW)) <= r.timestamp <= t1 for z, t0, t1 in ev if z == r.zone_id): ok += 1
    return {"n_events": len(ev), "events_detected": det, "event_recall": det / len(ev) if ev else None,
            "alert_hour_precision_event_aware": ok / len(a) if len(a) else None, "n_alert_hours": int(len(a)),
            "lead_time_h_mean": float(np.mean(leads)) if leads else None, "lead_time_h_median": float(np.median(leads)) if leads else None,
            "lead_time_h_min": float(np.min(leads)) if leads else None, "lead_time_h_max": float(np.max(leads)) if leads else None, "lead_times": leads}
d["alert_rf"] = d.pred_rf; d["alert_lr"] = d.pred_lr; d["alert_base"] = d.p_base
M["lead_time"] = {"definition": "Event = merged run of derived/synthetic inundation (depth>=5cm; gaps<=2h merged). Alert at hour s predicts state at s+1. Lead time = event onset - earliest alert hour in the 6h before onset.",
                  "threshold_baseline": lead_eval(d, "alert_base"), "logreg": lead_eval(d, "alert_lr"), "random_forest": lead_eval(d, "alert_rf")}
for k in M["lead_time"]:
    if isinstance(M["lead_time"][k], dict): M["lead_time"][k].pop("lead_times", None)

# ---------- 16,20 zone predictions + map data
zs = d.groupby(["zone_id", "zone", "lat", "lon"]).agg(actual_flood_hours=("flood_next1h", "sum"), rf_alert_hours=("pred_rf", "sum"),
        max_rf_prob=("p_rf", "max"), mean_rf_prob=("p_rf", "mean"), elevation_m=("elevation_m", "first"), drainage_mm_h=("drainage_mm_h", "first")).reset_index()
zs["zone_IoU_rf"] = zs.zone_id.map(M["zone_iou"]["random_forest"]["per_zone_IoU"]); zs.to_csv(RESULTS / "zone_predictions_test.csv", index=False)
peak_t = d.groupby("timestamp").p_rf.sum().idxmax(); snap = d[d.timestamp == peak_t].copy(); snap["alert_level"] = level(snap.p_rf.values)
snap = snap[["zone", "lat", "lon", "p_rf", "pred_rf", "alert_level", "flood_next1h", "rain_sum3h", "rain_fc_next1h"]]; snap.to_csv(RESULTS / "peak_event_snapshot.csv", index=False)
M["peak_snapshot"] = {"timestamp": str(peak_t), "origin": "MODEL PREDICTIONS using REAL Open-Meteo rainfall + synthetic/derived inundation labels (test period)"}
from map_utils import build_map, COL as col
fig = build_map(snap, f"peak test hour {peak_t} [MODEL PREDICTIONS, HYBRID DATA]"); fig.write_html(MAPS / "delhi_inundation_map.html", include_plotlyjs=True)
top = snap.sort_values("p_rf", ascending=False).iloc[0]
fig2, ax = plt.subplots(figsize=(8.5, 7.5)); ax.scatter(snap.lon, snap.lat, s=snap.p_rf * 1500 + 120, c=snap.alert_level.map(col), edgecolor="w", alpha=.85)
for r in snap.itertuples(): ax.annotate(f"{r.zone}\n{r.alert_level} {r.p_rf*100:.0f}%", (r.lon, r.lat), xytext=(6, 6), textcoords="offset points", fontsize=7)
ax.set_title(f"{top.alert_level} ALERT - highest risk: {top.zone}\nDelhi demonstration zones @ {peak_t} [MODEL PREDICTIONS - REAL RAINFALL + DERIVED LABELS]", color="white", backgroundcolor=col[top.alert_level], fontsize=10)
ax.set_xlabel("lon\n" + ZONE_DISCLAIMER); ax.set_ylabel("lat"); ax.grid(True)
plt.savefig(MAPS / "delhi_inundation_map.png", dpi=130); plt.close()

# ---------- real recorded-event case study (NRSC/ISRO, matched to Open-Meteo rainfall)
def _event_rain(ist_text):
    t_utc = pd.Timestamp(ist_text, tz="Asia/Kolkata").tz_convert("UTC").tz_localize(None)
    out = {"event_time_IST": ist_text, "event_time_UTC": str(t_utc)}
    for h in (3, 6, 12, 24, 48, 72):
        m = (om.timestamp > t_utc - pd.Timedelta(hours=h)) & (om.timestamp <= t_utc)
        out[f"rain_sum_{h}h_mm"] = float(om.loc[m, "rain_mm"].sum())
    nearest = om.iloc[(om.timestamp - t_utc).abs().argsort()[:1]].iloc[0]
    out["nearest_weather_hour_UTC"] = str(nearest.timestamp)
    out["nearest_hour_rain_mm"] = float(nearest.rain_mm)
    return out
M["real_event_validation"] = {
    "status": "CASE STUDY ONLY - not a dense labelled validation set",
    "nrsc_12jul2023": {**_event_rain("2023-07-12 18:00"), "source": "NRSC/ISRO Sentinel-1A flood inundation / standing water map, South West Delhi", "map_id": "2023/FL/DL/02-VAP/12-Jul-2023"},
    "nrsc_13jul2023": {**_event_rain("2023-07-13 06:00"), "source": "NRSC/ISRO RISAT1A-MRS-SAR flood inundation map, parts of Delhi", "map_id": "2023/FL/DL/04/13072023"},
    "quantitative_precision_recall_iou": "Not claimed from two raster map products without georeferenced vector polygons / dense negatives",
    "objective2": "PARTIAL"
}
(RESULTS / "real_event_validation.json").write_text(json.dumps(M["real_event_validation"], indent=2))

# ---------- model comparison figure + metrics dump
fig, ax = plt.subplots(figsize=(8, 4)); names = ["Threshold", "LogReg", "RandomForest"]
mets = [M["baseline_threshold_alarm"]["test"], M["classifiers"]["logreg"]["test"], M["classifiers"]["random_forest"]["test"]]
x = np.arange(3)
for i, k in enumerate(["precision", "recall", "f1"]): ax.bar(x + i * .25, [m[k] for m in mets], .25, label=k)
ax.set_xticks(x + .25); ax.set_xticklabels(names); ax.legend(); ax.set_title("Test metrics [Hybrid: real rainfall + derived inundation labels]"); plt.tight_layout(); plt.savefig(FIGS / "model_comparison.png", dpi=120); plt.close()
cmp_rows = []
for n, m, k in [("Rainfall-threshold baseline", M["baseline_threshold_alarm"]["test"], "threshold_baseline"), ("Logistic Regression", M["classifiers"]["logreg"]["test"], "logreg"),
                ("Random Forest", M["classifiers"]["random_forest"]["test"], "random_forest")]:
    (tn, fp), (fn_, tp) = m["confusion_matrix"]
    cmp_rows.append({"model": n, "accuracy": m["accuracy"], "precision": m["precision"], "recall": m["recall"], "f1": m["f1"], "roc_auc": m["roc_auc"], "pr_auc": m["pr_auc"],
        "TN": tn, "FP": fp, "FN": fn_, "TP": tp, "pooled_zone_IoU": M["zone_iou"][k]["pooled_IoU"], "mean_hourly_zone_IoU": M["zone_iou"][k]["mean_hourly_IoU_over_hours_with_any_flood_or_alert"],
        "events_detected": M["lead_time"][k]["events_detected"], "n_events": M["lead_time"][k]["n_events"], "median_lead_h": M["lead_time"][k]["lead_time_h_median"],
        "evaluation": SYNTH_LABEL})
pd.DataFrame(cmp_rows).to_csv(RESULTS / "model_comparison.csv", index=False)
def clean(o):
    if isinstance(o, dict): return {str(k): clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)): return [clean(v) for v in o]
    if isinstance(o, (np.floating, np.integer)): return o.item()
    return o
(RESULTS / "metrics.json").write_text(json.dumps(clean(M), indent=2))
print(json.dumps(clean({k: M[k] for k in ["split", "rain_forecast", "heavy_rain_threshold", "baseline_threshold_alarm", "classifiers"]}), indent=1)[:6000])
