"""Writes README.md from results/metrics.json + config (so README numbers can never drift from the executed results)."""
import json, sys
from pathlib import Path
from config import *
M = json.loads((RESULTS / "metrics.json").read_text()); cmp = M["classifiers"]; b = M["baseline_threshold_alarm"]["test"]; l = cmp["logreg"]["test"]; r = cmp["random_forest"]["test"]
z = M["zone_iou"]; lt = M["lead_time"]; rf = M["rain_forecast"]; s = M["split"]
def row(n, m, k): return f"| {n} | {m['accuracy']:.4f} | {m['precision']:.3f} | {m['recall']:.3f} | {m['f1']:.3f} | {m['roc_auc']:.3f} | {m['confusion_matrix']} | {z[k]['pooled_IoU']:.3f} | {lt[k]['events_detected']}/{lt[k]['n_events']} | {lt[k]['lead_time_h_median']:.0f} h |"
obj = "\n".join(f"{i}. {o}" for i, o in enumerate(OBJECTIVES, 1))
txt = f"""# FloodGuard NW India — Heavy Rainfall Early Warning and Urban Inundation Prediction

**Project:** Heavy Rainfall Early Warning and Urban Inundation Prediction (app name: FloodGuard NW India)
**Course:** CSE276 – Artificial Intelligence · **University:** Lovely Professional University · **Section:** K3P25OR · **Group:** G1

| Member | Registration No. | Roll No. |
|---|---|---|
| Aditi | 12510057 | RK3P25ORB64 |
| Deepika | 12519640 | RK3P25ORB32 |

**Source:** Smart India Hackathon 2026 · **Problem Statement ID:** SIH26071 · **Organisation:** Ministry of Earth Sciences (MoES)

**Official problem statement:** "{PROBLEM_STATEMENT}"

## Official objectives (unchanged)
{obj}

Mandatory baseline: {BASELINE_NAME}. Mandatory deliverable: {DELIVERABLE}

## Real vs synthetic data (read this first)
| Label | In this project |
|---|---|
| REAL OBSERVED DATA | **None integrated.** No legitimate public Delhi rainfall or recorded flood-event data could be retrieved in the build environment (see `data/DATA_SOURCES.md`) |
| HISTORICAL DATA | None used (optional Open-Meteo script provided, never run here) |
| SYNTHETIC EDUCATIONAL DATA | All data behind every reported number (seed 42) |
| SIMULATED RESULTS / MODEL PREDICTIONS | Metrics, maps and alerts produced by the code on the synthetic data |
| USER INPUT | Values typed in the app's predictor |

**Evaluation on synthetic educational data.** {RECORDED_EVENT_LIMIT} Objective 2 is therefore only PARTIALLY supported, and results do not show real Delhi flood-prediction accuracy.

**Zone terminology:** the 12 locations (e.g. Najafgarh, ITO, Okhla) are **demonstration zones** named after Delhi localities. {ZONE_DISCLAIMER} Their elevation, drainage and imperviousness are invented; they are not verified flood hotspots.

**Why synthetic data:** {REAL_RAIN_STATEMENT} {SYNTH_WHY}

## Disclaimer
**{EDU_DISCLAIMER}**

## Architecture
```
synthetic generator (seed 42) -> validation + per-station past-only features
   -> next-1h rainfall forecast (HistGradientBoosting vs persistence)
   -> heavy-rainfall threshold alarm (mandatory baseline)
   -> Logistic Regression / Random Forest inundation probability -> YES/NO
   -> graded alert LOW / MODERATE / HIGH / SEVERE
   -> evaluation (P/R/F1, ROC-AUC, confusion matrix, zone IoU, lead time, FP/FN)
   -> Streamlit app FloodGuard NW India + Delhi demonstration-zone map with alert banner
```

## Datasets
- `data/raw/synthetic_rainfall_hourly.csv` — {M['validation']['rain_rows']:,} station-hours (SYNTHETIC EDUCATIONAL DATA)
- `data/raw/synthetic_flood_zone_hourly.csv` — {M['validation']['flood_rows']:,} zone-hours, 12 demonstration zones (SYNTHETIC EDUCATIONAL DATA)
- `data/cleaned/` — engineered features and test predictions (generated)
- `data/DATA_SOURCES.md` — source register (real sources investigated, none integrated); `data/reference/` — empty template for recorded flood events

## Prerequisites
Windows 10/11, Python 3.10 or newer (from python.org, "Add Python to PATH" ticked), internet for `pip install` and for map base-map tiles. Optional: Node.js (only to rebuild the slides), Microsoft Word or LibreOffice (only to rebuild the PDF report).

## Run on Windows
Open Command Prompt in the project folder (the folder containing this README) and run:
```
run_pipeline.bat
run_app.bat
```
`run_pipeline.bat` creates `.venv`, installs `requirements.txt`, then runs `python src\\generate_data.py`, `python src\\run_pipeline.py`, `python src\\prepare_kaggle.py` and `python tests\\test_no_leakage.py`. `run_app.bat` starts the app at http://localhost:8501.

Manual fallback:
```
python -m venv .venv
.venv\\Scripts\\activate
pip install -r requirements.txt
python src\\generate_data.py
python src\\run_pipeline.py
streamlit run app\\app.py
```
Windows has **not** been tested by the authors of this build (it was developed and tested on Linux); please run the commands once on your laptop before the demo.

## Pipeline, model training and evaluation
`python src\\run_pipeline.py` trains on 2019–2020, selects thresholds on 2021 (validation) and evaluates once on 2022 (test). Notebooks `notebooks/01_eda.ipynb`, `02_model_training.ipynb`, `03_evaluation.ipynb` use the same data, models and results (rebuild: `pip install -r requirements-optional.txt`, then `python notebooks\\_build_notebooks.py`). Tests: `python tests\\test_no_leakage.py`, `python tests\\test_core_logic.py`, `python tests\\test_app_pages.py`, `python tests\\test_predictor_levels.py`, `python tests\\final_check.py`, `python tests\\consistency_check.py`.

## App
`streamlit run app\\app.py` — pages: Dashboard, Rainfall Forecast, Flood / Inundation Predictor, Inundation Map, Model Performance, Dataset Explorer, AI Assistant, About / Methodology. Dark dashboard theme in `app/ui.py`; maps use Folium (OpenStreetMap tiles with a dark filter). Demo order: Dashboard → Predictor (press *Predict Flood Risk*, try the four example scenarios) → Inundation Map (click a marker) → Model Performance.

## Test results (executed code; evaluation on synthetic educational data)
Split: train {s['train_rows']:,} / validation {s['val_rows']:,} / test {s['test_rows']:,} zone-hours ({s['test_pos']} positives in test). Baseline: 3 h rain ≥ {M['heavy_rain_threshold']['selected_mm_3h']:.1f} mm. Selected inundation model for alert grading: Random Forest (decision threshold {M['alert_levels']['t']:.3f}).

| Model | Accuracy | Precision | Recall | F1 | ROC-AUC | Confusion [[TN,FP],[FN,TP]] | Pooled zone IoU | Events found | Median lead |
|---|---|---|---|---|---|---|---|---|---|
{row('Rainfall-threshold baseline', b, 'threshold_baseline')}
{row('Logistic Regression', l, 'logreg')}
{row('Random Forest', r, 'random_forest')}

Rainfall forecast (test): persistence MAE {rf['persistence']['test']['MAE']:.3f} / RMSE {rf['persistence']['test']['RMSE']:.3f}; HistGradientBoosting MAE {rf['test']['MAE']:.3f} / RMSE {rf['test']['RMSE']:.3f}. The AI forecaster does **not** clearly beat persistence.

## Outputs
`results/metrics.json`, `results/model_comparison.csv`, `results/figures/*.png`, `results/maps/delhi_inundation_map.html|png`, `results/zone_predictions_test.csv`, `results/fp_fn_*.csv`, `results/feature_importance.csv`, `models/*.joblib`, `report/K3P25OR_CSE276_G1_CA1_Report.pdf` (+ `.docx` source), `presentation/K3P25OR_CSE276_G1_CA1_Slides.pptx`.

## Folder structure
```
K3P25OR_CSE276_G1_CA1/
├── app/            app.py (Streamlit), ui.py (theme, cards, Folium map)
├── data/           raw, cleaned, kaggle_upload, reference, DATA_SOURCES.md
├── notebooks/      01_eda, 02_model_training, 03_evaluation (.ipynb)
├── presentation/   K3P25OR_CSE276_G1_CA1_Slides.pptx (+ build_slides.js), VIVA_QA.md
├── report/         K3P25OR_CSE276_G1_CA1_Report.pdf / .docx (+ build_report.py)
├── results/        metrics.json, model_comparison.csv, figures/, maps/
├── src/            generate_data.py, run_pipeline.py, map_utils.py, predict_utils.py, ...
├── models/  tests/  .streamlit/
├── README.md  requirements.txt  requirements-optional.txt  TASKS.md  FINAL_SUBMISSION_AUDIT.md  run_pipeline.bat  run_app.bat
```

## Kaggle dataset (manual upload — nothing is published automatically)
Kaggle URL: {KAGGLE_URL}
Upload exactly these 4 files from `data/kaggle_upload/`: `synthetic_flood_zone_hourly.csv`, `synthetic_rainfall_hourly.csv`, `data_dictionary.csv`, `README.md`. Choose and set the licence yourselves. After uploading, run `python src\\set_kaggle_url.py <your Kaggle URL>` to insert the link into the README, dataset README, report, and slides.

## Student actions still required
Instructor name, signatures and submission date; Appendix A contributions; confirm the AI-tool list in the declaration; capture the 5 app screenshots (report Figs. 7–11); verify every reference against its source; choose the Kaggle licence, upload the 4 files and run `python src\\set_kaggle_url.py <url>`; run `run_pipeline.bat` and `run_app.bat` on the final Windows laptop. See `FINAL_SUBMISSION_AUDIT.md`.

## Limitations
Synthetic labels follow a rule the models can learn; no recorded-event validation (Objective 2 only PARTIAL); point-based demonstration zones with invented attributes; one-hour median lead time; {lt['random_forest']['n_events']} test events; the forecaster is not clearly better than persistence; not for real warnings. AI tools were used for development support, debugging, documentation and UI improvement (see the report's declaration).
"""
(ROOT / "README.md").write_text(txt, encoding="utf-8"); print("README.md written")
