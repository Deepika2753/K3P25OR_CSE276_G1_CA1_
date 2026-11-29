# FloodGuard NW India — CSE276 CA-1

**Project:** Heavy Rainfall Early Warning and Urban Inundation Prediction  
**Section:** K3P25OR · **Group:** G1  
**Members:** Aditi (12510057, RK3P25ORB64) · Deepika (12519640, RK3P25ORB32)  
**Source:** Smart India Hackathon 2026 · SIH26071 · Ministry of Earth Sciences (MoES)
## Live Demo

**Streamlit App:** [Open FloodGuard NW India](https://floodguard-nw-india.streamlit.app/)

**GitHub Repository / Source Code:** [View Source Code](https://github.com/Deepika2753/K3P25OR_CSE276_G1_CA1_)

- **Project Presentation:** [View / Download PPT](presentation/FloodGuard_CSE276_G1_CA1_Slides.pptx)
- **Project Report:** [View / Download Report](report/K3P25OR_CSE276_G1_CA1_Report.pdf)

## Official problem statement
“Warnings are issued for rainfall but not for where water will actually stand, so cities evacuate the wrong streets or none at all.”

## Official objectives
1. Build a warning system that forecasts heavy rainfall and converts it into a predicted inundation map with a graded alert.
2. Produce a rainfall-to-inundation model with alert lead time and zone-level accuracy against recorded events.
3. Report alert precision/recall on flood events, lead time, zone-level IoU.

**Mandatory baseline:** Rainfall-threshold alarm.  
**Mandatory deliverable:** City map with predicted inundation zones and alert banner.

## Data honesty
**Hybrid evaluation: REAL Open-Meteo rainfall/weather with synthetic educational inundation labels.**

- REAL historical/reanalysis weather: uploaded Open-Meteo hourly file, approximately 28.576448 N, 77.18678 E, 2021-2025. The model uses June-September monsoon seasons.
- REAL recorded-event evidence: NRSC/ISRO flood maps for 12 July 2023 18:00 IST and 13 July 2023 06:00 IST.
- DERIVED/SYNTHETIC: the one real rainfall series is replicated across five virtual station labels as a regional driver; the 12 demonstration-zone static attributes and inundation labels are educational.
- Demonstration zones — not official administrative boundaries.
- Objective 2 remains **PARTIAL** because two raster flood maps are not a dense, georeferenced hourly labelled training/evaluation set. No precision/recall/IoU is fabricated from them.

## Chronological modelling split
- Train: **2021-2022** monsoon seasons
- Validation: **2023** monsoon season
- Test: **2024** monsoon season
- 2025 is retained as a dry-year stress period and is not used for threshold/model selection.

Rows: train 70,200, validation 35,136, test 35,136. Test derived flood positives: 153.

## Final executed results
### Rainfall forecast (real Open-Meteo rainfall)
- Persistence test MAE: **0.338 mm/h**, RMSE: **1.250**
- HistGradientBoosting test MAE: **0.376 mm/h**, RMSE: **1.165**
- The learned model improves RMSE but not MAE versus persistence; no blanket superiority claim is made.

### Mandatory rainfall-threshold baseline
- 3-hour threshold: **15.1 mm**
- Test precision **0.398**, recall **0.967**, F1 **0.564**, pooled zone IoU **0.393**

### Logistic Regression
- Test precision **0.502**, recall **0.758**, F1 **0.604**, ROC-AUC **0.961**, pooled zone IoU **0.433**

### Random Forest (active alert model)
- Test precision **0.409**, recall **0.928**, F1 **0.568**, ROC-AUC **0.981**, pooled zone IoU **0.397**
- Detected 30/36 derived test events; median lead **1 h**.

## Real-event case study
- NRSC 12 Jul 2023 18:00 IST: Open-Meteo rainfall in preceding 72 h = **44.1 mm**.
- NRSC 13 Jul 2023 06:00 IST: preceding 72 h = **35.3 mm**.
- NRSC states the 13 July product is rapid-mapping/preliminary and not ground-verified. The project therefore uses these maps as case-study evidence only.

## Run
```bat
run_pipeline.bat
run_app.bat
```
Or manually:
```bash
pip install -r requirements.txt
python src/run_pipeline.py
streamlit run app/app.py
```

The pipeline writes models to `models/`, metrics and figures to `results/`, and cleaned features to `data/cleaned/`.

## Project structure
`app/`, `data/`, `models/`, `notebooks/`, `presentation/`, `report/`, `results/`, `src/`, `tests/`.

## Safety
Educational university prototype. Predictions shown here must not replace official IMD, NDMA, DDMA, MoES or government emergency warnings.

## Machine-readable consistency summary
Hybrid evaluation: REAL Open-Meteo rainfall/weather with synthetic educational inundation labels.
Total hybrid flood table: 175,596 zone-hours across 12 demonstration zones.
Random Forest decision threshold: 0.053.
Baseline: accuracy 0.9935, ROC-AUC 0.995, events 31/36, confusion [[34759, 224], [5, 148]].
Logistic Regression: accuracy 0.9957, ROC-AUC 0.961, events 16/36, confusion [[34868, 115], [37, 116]].
Random Forest: accuracy 0.9939, ROC-AUC 0.981, events 30/36, confusion [[34778, 205], [11, 142]].


### Model compatibility
The saved joblib models and pipeline use **scikit-learn 1.8.0**. `requirements.txt` pins this version. If a model-loading error occurs, rerun `run_pipeline.bat`; it reinstalls the pinned dependencies and regenerates both model files locally.
