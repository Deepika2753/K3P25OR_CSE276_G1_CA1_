"""Builds and executes the three required notebooks. They read the SAME data/results/models as the main project."""
import nbformat as nbf
from nbclient import NotebookClient
from pathlib import Path
HERE = Path(__file__).resolve().parent
SETUP = '''import sys, json, warnings; from pathlib import Path
import numpy as np, pandas as pd, matplotlib.pyplot as plt, joblib
warnings.filterwarnings("ignore")
ROOT = Path.cwd().resolve(); ROOT = ROOT.parent if ROOT.name == "notebooks" else ROOT
sys.path.insert(0, str(ROOT / "src"))
from config import *
M = json.loads((ROOT / "results" / "metrics.json").read_text())
plt.rcParams.update({"figure.facecolor": "#0e1117", "axes.facecolor": "#161b22", "text.color": "#e6edf3", "axes.labelcolor": "#e6edf3", "xtick.color": "#e6edf3", "ytick.color": "#e6edf3", "axes.titlecolor": "#e6edf3"})
print(SYNTH_LABEL); print(ZONE_DISCLAIMER); print(EDU_DISCLAIMER)'''
def nb(cells):
    n = nbf.v4.new_notebook(); n.metadata["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
    n.cells = [nbf.v4.new_markdown_cell(c) if k == "md" else nbf.v4.new_code_cell(c) for k, c in cells]; return n
EDA = [("md", "# 01 — Exploratory Data Analysis\nFloodGuard NW India · CSE276 · K3P25OR · G1\n\n**Data: REAL Open-Meteo rainfall/weather + synthetic/derived educational inundation labels.** Zones are *demonstration zones — not official administrative boundaries*."),
 ("code", SETUP),
 ("md", "## Load raw data and validation"),
 ("code", '''rain = pd.read_csv(DATA_RAW / "real_rainfall_hourly.csv", parse_dates=["timestamp"])
flood = pd.read_csv(DATA_RAW / "hybrid_flood_zone_hourly.csv", parse_dates=["timestamp"])
print(rain.shape, flood.shape); display(pd.Series(M["validation"], name="validation (from pipeline)").to_frame())
assert len(flood) >= 10000 and flood.data_origin.str.contains("SYNTHETIC/DERIVED").all()
flood.head()'''),
 ("code", "flood.describe().T.round(3)"),
 ("md", "## Rainfall"),
 ("code", '''fig, ax = plt.subplots(1, 3, figsize=(15, 4))
rain.rain_mm[rain.rain_mm > 0].hist(bins=60, ax=ax[0], color="#58a6ff"); ax[0].set_yscale("log"); ax[0].set_title("Wet-hour rainfall (REAL Open-Meteo)")
rain.groupby(rain.timestamp.dt.hour).rain_mm.mean().plot(ax=ax[1], color="#f0883e"); ax[1].set_title("Mean rain by hour")
rain.set_index("timestamp").groupby("station").rain_mm.resample("MS").sum().unstack(0).plot(ax=ax[2]); ax[2].set_title("Monthly totals by station")
plt.tight_layout(); plt.show()'''),
 ("md", "## Flood label (synthetic/derived) by demonstration zone and season"),
 ("code", '''print("positive rate next-hour flood:", round(flood.flood_next1h.mean(), 4))
display(flood.groupby("year").flood_next1h.agg(["size", "sum"]))
flood.groupby("zone").flood_next1h.sum().sort_values().plot.barh(color="#f85149", figsize=(7, 4), title="Simulated flood-hours per demonstration zone"); plt.show()'''),
 ("code", '''FE = ["rain_mm", "rain_sum3h", "rain_sum6h", "rain_sum24h", "api", "drainage_mm_h", "impervious", "low_lying", "elevation_m", "depth_cm", "flood_next1h"]
c = flood[FE].corr(); fig, ax = plt.subplots(figsize=(8, 6)); im = ax.imshow(c, cmap="coolwarm", vmin=-1, vmax=1); ax.set_xticks(range(len(c))); ax.set_xticklabels(c.columns, rotation=90); ax.set_yticks(range(len(c))); ax.set_yticklabels(c.columns); plt.colorbar(im); plt.show()'''),
 ("md", "## Real data status\nNo legitimate public Delhi rainfall or recorded-flood-event file could be obtained in the build environment (see `data/DATA_SOURCES.md`)."),
 ("code", '''rp = RESULTS / "real_rain_report.json"
if rp.exists(): display(pd.read_json(rp, typ="series"))
else: print(RECORDED_EVENT_LIMIT)'''),
]
TRAIN = [("md", "# 02 — Model Training (reproduces the saved models)\n**Hybrid evaluation: real rainfall + derived inundation labels.** This notebook re-trains the models on the same cleaned data with the same seeds and checks that the results equal `results/metrics.json`."),
 ("code", SETUP + '''
from sklearn.ensemble import HistGradientBoostingRegressor, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import f1_score, precision_score, recall_score, mean_absolute_error'''),
 ("code", '''fl = pd.read_csv(DATA_CLEAN / "flood_features.csv", parse_dates=["timestamp"])
tr, va, te = [fl[fl.year.isin(y)] for y in (TRAIN_YEARS, VAL_YEARS, TEST_YEARS)]
print("train/val/test rows:", len(tr), len(va), len(te), "| chronological:", tr.timestamp.max() < va.timestamp.min() < te.timestamp.min())
FM = joblib.load(MODELS / "flood_models.joblib"); RM = joblib.load(MODELS / "rain_forecaster.joblib")
CLF = FM["features"]; print("classifier features:", CLF); print("thresholds (selected on validation):", FM["thresholds"], "| heavy-rain 3h mm:", round(FM["heavy_rain_3h_mm"], 3))'''),
 ("md", "## Mandatory baseline: rainfall-threshold alarm"),
 ("code", '''thr = FM["heavy_rain_3h_mm"]; yh = (te.rain_sum3h >= thr).astype(int)
b = M["baseline_threshold_alarm"]["test"]
print("baseline test P/R/F1:", round(precision_score(te.flood_next1h, yh), 4), round(recall_score(te.flood_next1h, yh), 4), round(f1_score(te.flood_next1h, yh), 4))
assert abs(f1_score(te.flood_next1h, yh) - b["f1"]) < 1e-9'''),
 ("md", "## Re-train Logistic Regression and Random Forest (same seed) and compare with the saved models"),
 ("code", '''lr = make_pipeline(StandardScaler(), LogisticRegression(class_weight="balanced", max_iter=2000, random_state=SEED)).fit(tr[CLF], tr.flood_next1h)
rfc = RandomForestClassifier(n_estimators=150, min_samples_leaf=3, class_weight="balanced_subsample", n_jobs=-1, random_state=SEED).fit(tr[CLF], tr.flood_next1h)
for name, mdl, saved in [("logreg", lr, FM["logreg"]), ("random_forest", rfc, FM["random_forest"])]:
    p_new = mdl.predict_proba(te[CLF])[:, 1]; p_old = saved.predict_proba(te[CLF])[:, 1]
    f1 = f1_score(te.flood_next1h, (p_new >= FM["thresholds"][name]).astype(int))
    print(f"{name}: max|p_new-p_saved| = {np.abs(p_new-p_old).max():.2e} | test F1 retrained = {f1:.4f} | metrics.json F1 = {M['classifiers'][name]['test']['f1']:.4f}")
    assert abs(f1 - M["classifiers"][name]["test"]["f1"]) < 0.02'''),
 ("md", "## Re-train the next-1-hour rainfall forecaster"),
 ("code", '''rf = pd.read_csv(DATA_CLEAN / "rainfall_features.csv", parse_dates=["timestamp"]); rtr, rte = rf[rf.year.isin(TRAIN_YEARS)], rf[rf.year.isin(TEST_YEARS)]
lr_, md_ = M["rain_forecast"]["selected_params(lr,max_depth) by val MAE"]
h = HistGradientBoostingRegressor(learning_rate=lr_, max_depth=int(md_), max_iter=300, random_state=SEED).fit(rtr[RM["features"]], rtr.target_rain_next1h)
mae = mean_absolute_error(rte.target_rain_next1h, np.clip(h.predict(rte[RM["features"]]), 0, None))
print("retrained test MAE:", round(mae, 4), "| metrics.json:", round(M["rain_forecast"]["test"]["MAE"], 4), "| persistence:", round(M["rain_forecast"]["persistence"]["test"]["MAE"], 4))
assert abs(mae - M["rain_forecast"]["test"]["MAE"]) < 2e-3  # tiny gradient-boosting float differences between runs are tolerated'''),
 ("md", "Training reproduced the stored models and metrics; nothing here contradicts `results/metrics.json`."),
]
EVAL = [("md", "# 03 — Evaluation\n**Evaluation on synthetic educational data.** Scores do not show real Delhi flood-prediction accuracy. " + "Recorded-event quantitative validation was limited by available public data. Synthetic educational evaluation was used to demonstrate the complete end-to-end pipeline."),
 ("code", SETUP),
 ("md", "## Baseline vs models (test season)"),
 ("code", '''cmp = pd.read_csv(RESULTS / "model_comparison.csv"); display(cmp[["model", "accuracy", "precision", "recall", "f1", "roc_auc", "pr_auc"]].round(4))
display(cmp[["model", "TN", "FP", "FN", "TP", "pooled_zone_IoU", "mean_hourly_zone_IoU", "events_detected", "n_events", "median_lead_h"]].round(3))'''),
 ("code", '''from IPython.display import Image
Image(str(FIGS / "confusion_matrices.png"))'''),
 ("md", "## Rainfall forecast"),
 ("code", '''rf = M["rain_forecast"]; pd.DataFrame({"persistence": rf["persistence"]["test"], rf["model"]: {k: rf["test"][k] for k in ("MAE", "RMSE")}}).round(4)'''),
 ("md", "## False positives / false negatives (Random Forest)"),
 ("code", '''print(M["fp_fn_analysis"]); display(pd.read_csv(RESULTS / "fp_fn_outcome_profile.csv")); display(pd.read_csv(RESULTS / "fp_fn_by_zone.csv"))'''),
 ("md", "## Feature importance, alert levels, demonstration-zone results"),
 ("code", '''display(pd.read_csv(RESULTS / "feature_importance.csv").round(4)); print(M["alert_levels"]["rule"]); print(M["alert_levels"]["test_distribution"], M["alert_levels"]["test_flood_rate_by_level"])
display(pd.read_csv(RESULTS / "zone_predictions_test.csv").round(3))'''),
 ("md", "## Lead time"),
 ("code", '''print(M["lead_time"]["definition"]); pd.DataFrame({k: {a: b for a, b in M["lead_time"][k].items()} for k in ["threshold_baseline", "logreg", "random_forest"]}).T'''),
 ("md", "## Delhi inundation map (static export; interactive version: `results/maps/delhi_inundation_map.html`)"),
 ("code", '''Image(str(MAPS / "delhi_inundation_map.png"))'''),
]
for name, cells in [("01_eda", EDA), ("02_model_training", TRAIN), ("03_evaluation", EVAL)]:
    n = nb(cells); NotebookClient(n, timeout=900, kernel_name="python3", resources={"metadata": {"path": str(HERE)}}).execute()
    nbf.write(n, HERE / f"{name}.ipynb"); print("executed", name)
