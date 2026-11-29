# FINAL SUBMISSION AUDIT — FloodGuard NW India

Generated after real-rainfall migration on 24 Nov 2026.

| Requirement | Status | Evidence / note |
|---|---|---|
| Exact project title / group metadata | PASS | README, report, slides |
| Exact SIH problem statement | PASS | README, report, slides/app methodology |
| Exact three objectives | PASS | README, report, slides |
| Real rainfall/weather integrated | PASS | Open-Meteo 2021–2025 CSV in `data/raw/`; monsoon seasons used in modelling |
| Recorded flood observations included | PASS | NRSC/ISRO 12 Jul and 13 Jul 2023 PDFs in `data/reference/` |
| Dense real flood labels available | PARTIAL | Only two raster map products; no dense hourly georeferenced label set |
| Objective 1 | PASS | Real-rainfall forecast → threshold → flood-risk model → alert → map |
| Objective 2 | PARTIAL | Real NRSC case study included; quantitative classifier labels remain derived/synthetic |
| Objective 3 | PASS WITH LIMITATION | Precision/recall/lead time/zone IoU computed on hybrid real-rainfall + derived-label test data; not claimed as real Delhi flood accuracy |
| Mandatory rainfall-threshold baseline | PASS | 3-h threshold 15.1 mm selected on validation only |
| Persistence rainfall baseline | PASS | Executed and compared |
| Rainfall model | PASS | HistGradientBoostingRegressor, real Open-Meteo rainfall |
| Logistic Regression | PASS | Executed |
| Random Forest | PASS | Executed; active alert model |
| Chronological split / no leakage | PASS | Train 2021–22, validation 2023, test 2024; leakage test passed |
| Real-event case study | PASS | 12 Jul 2023 and 13 Jul 2023 NRSC maps matched to rainfall timing |
| Map + alert banner | PASS | HTML/PNG map + Streamlit UI |
| LOW/MODERATE/HIGH/SEVERE alerts | PASS | Deterministic probability-band logic |
| Eight Streamlit pages present | PASS | `app/app.py` |
| Dark navy/cyan FloodGuard design preserved | PASS | Existing UI preserved and updated; static previews included in report |
| Notebooks | PASS | 01 EDA, 02 training, 03 evaluation rebuilt and executed without errors |
| Core tests | PASS | `test_no_leakage.py` and `test_core_logic.py` passed |
| Streamlit UI test in this container | STUDENT ACTION REQUIRED | Container lacks Streamlit package and has no package-download network; install from `requirements.txt` and run on Windows |
| README reproducibility | PASS | Install/run/data/method/results documented |
| Report structure | PASS | Template headings retained; TOC added |
| Report formatting | PASS | A4, TNR 12 pt body, 1.5 spacing, 1-inch margins |
| Report figures/tables | PASS | Numbered/captioned; static UI previews replace placeholders |
| Presentation | PASS | 10-slide PPTX rebuilt with final metrics |
| Consistency across README/report/slides/results | PASS | `tests/consistency_check.py` passed |
| Final report PDF | PASS | `report/K3P25OR_CSE276_G1_CA1_Report.pdf` |
| Final slides PPTX | PASS | `presentation/K3P25OR_CSE276_G1_CA1_Slides.pptx` |
| Instructor name | STUDENT ACTION REQUIRED | Not provided; intentionally not invented |
| Signatures/date | STUDENT ACTION REQUIRED | Human-only |
| Individual contribution table | STUDENT ACTION REQUIRED | Must be confirmed by Aditi/Deepika |
| CSE276 syllabus unit numbers | STUDENT ACTION REQUIRED | Exact syllabus not supplied in this run |

## Final executed metrics
- Persistence test MAE/RMSE: 0.338 / 1.250
- HistGradientBoosting test MAE/RMSE: 0.376 / 1.165
- Baseline test P/R/F1: 0.398 / 0.967 / 0.564
- Logistic Regression test P/R/F1: 0.502 / 0.758 / 0.604
- Random Forest test P/R/F1: 0.409 / 0.928 / 0.568
- Pooled zone IoU: baseline 0.393, LR 0.433, RF 0.397

## Final verdict
**SUBMISSION READY WITH DOCUMENTED OBJECTIVE-2 LIMITATION AND HUMAN-ONLY FIELDS REMAINING.**
