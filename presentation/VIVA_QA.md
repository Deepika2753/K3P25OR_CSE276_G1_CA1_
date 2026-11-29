# Viva questions and short answers (numbers read from results/metrics.json; evaluation on synthetic educational data)

**1. What is the official problem and where is it from?**

"Warnings are issued for rainfall but not for where water will actually stand, so cities evacuate the wrong streets or none at all." It is Problem Statement SIH26071 of the Smart India Hackathon 2026, posed by the Ministry of Earth Sciences (MoES). Rainfall is warned for areas, but people need to know which streets will hold water.

**2. What are the three official objectives?**

(1) Build a warning system that forecasts heavy rainfall and converts it into a predicted inundation map with a graded alert. (2) Produce a rainfall-to-inundation model with alert lead time and zone-level accuracy against recorded events. (3) Report alert precision/recall on flood events, lead time, zone-level IoU. Mandatory baseline: Rainfall-threshold alarm Mandatory deliverable: City map with predicted inundation zones and alert banner.

**3. What is the dataset strategy?**

A hybrid strategy: real public rainfall and historical flood data would be used where legitimately available; synthetic educational data is used for the environmental features and flood labels that are not available together publicly. In this build only synthetic data could be used.

**4. Why synthetic data?**

Synthetic educational flood-risk data was used to demonstrate the inundation-prediction pipeline because a complete matched Delhi dataset containing rainfall, drainage, soil, river, urban and recorded inundation labels was not publicly available.

**5. What real-data limitations did you meet?**

The public sources I tried (Open-Meteo, IMD, data.gov.in, NASA POWER) could not be reached from the build environment, and the GitHub repositories found had no licence or no verifiable provenance, so nothing real was integrated (data/DATA_SOURCES.md).

**6. Why is Objective 2 only PARTIAL?**

Recorded-event quantitative validation was limited by available public data. Synthetic educational evaluation was used to demonstrate the complete end-to-end pipeline. Lead time and zone IoU were measured against simulated events, not recorded events.

**7. How did you avoid data leakage?**

Chronological split by season (train 2019-20, validation 2021, test 2022); lag and rolling features are computed per station from current and past values only; the next-hour rainfall is a target and never an input; the scaler is fitted on training data only; thresholds are chosen on validation; the test season is used once; the forecast feature given to the classifier is out-of-fold for training seasons. tests/test_no_leakage.py and tests/test_core_logic.py check this.

**8. How does rainfall forecasting work and what is the persistence baseline?**

A HistGradientBoostingRegressor predicts the next-hour rainfall from lags, rolling sums, an antecedent-wetness index and hour. Persistence predicts that next hour equals the current hour. Test MAE/RMSE: persistence 0.306/1.490, AI 0.362/1.444.

**9. Why does persistence beat the AI model on one rainfall metric?**

Persistence has the lower MAE because simulated rain arrives in spells, so the current hour is already a strong predictor, and a squared-error model pays on MAE for occasional over-prediction. The AI model has slightly lower test RMSE. The result is mixed and no clear improvement is claimed.

**10. What is the rainfall-threshold baseline?**

An alarm when 3-hour rainfall is at least 25.0 mm, a threshold chosen on validation data. It uses rainfall only. Test precision 0.593, recall 0.622, F1 0.607.

**11. Why Logistic Regression and Random Forest?**

Logistic Regression is a simple, interpretable linear baseline model; Random Forest captures non-linear interactions between rainfall, wetness and zone attributes and gives feature importance.

**12. What do Accuracy, Precision, Recall, F1 and ROC-AUC mean here?**

Accuracy is the share of correct hours (above 0.99 for every model only because floods are about 1% of hours). Precision is the share of alerts that were real floods; recall is the share of floods that were alerted; F1 is their harmonic mean; ROC-AUC measures ranking quality over all thresholds. Random Forest test: precision 0.707, recall 0.793, F1 0.747, ROC-AUC 0.991. Logistic Regression: 0.799, 0.726, 0.760, 0.988.

**13. What is the confusion matrix?**

For the Random Forest on the test season: TN 30,874, FP 54, FN 34, TP 130.

**14. Explain false positives and false negatives.**

FP = alert but no simulated flood; FN = flood without alert. Missed floods are marginal events: mean current depth 9.0 cm, close to the 5 cm threshold, and 38% had no rain in the current hour. False alarms occur when heavy rain stays below the flood depth because of the random term in the synthetic depth.

**15. What is zone-level IoU?**

Intersection over union between the set of predicted flooded demonstration zones and the set of simulated flooded zones, per hour; pooled IoU sums intersections and unions. Test pooled IoU: baseline 0.436, Logistic Regression 0.613, Random Forest 0.596.

**16. What is lead time and how was it measured?**

For each simulated flood event, lead time is the event onset minus the earliest alert in the 6 hours before it. Random Forest found 37 of 59 events with median lead 1 h (range 1-2 h). It is short because the simulated flooding reacts within the hour; it is a simulated, not a recorded-event, lead time.

**17. How are the LOW / MODERATE / HIGH / SEVERE alerts defined?**

LOW p<0.5*t ; MODERATE 0.5t<=p<t ; HIGH t<=p<t+(1-t)/2 ; SEVERE above; t = validation-selected RF threshold This banding is a design choice, not an official scale.

**18. What are the most important features?**

Top Random Forest features by impurity importance: rain_sum3h (0.218), rain_fc_next1h (0.190), rain_mm (0.141), rain_max6h (0.134), rain_sum6h (0.095).

**19. How were train/validation/test sets chosen?**

By season: train 2019-2020 (62,136 rows, 626 positives), validation 2021 (31,104, 457), test 2022 (31,092, 164).

**20. Why Streamlit, Folium and Plotly?**

Streamlit gives a fast Python web app that runs locally on Windows; Folium draws the Leaflet map of demonstration zones with popups; Plotly draws interactive charts.

**21. What is the AI Assistant and is it the flood model?**

It is a deterministic, rule-based Q&A helper that looks up executed results and project facts. It is not the flood model, uses no LLM and is optional.

**22. What are the demonstration zones?**

Twelve locations named after Delhi localities and used as labels only. Demonstration zones — not official administrative boundaries. Their elevation, drainage and imperviousness are invented; they are not verified flood hotspots.

**23. What are the main limitations?**

Synthetic flood labels follow a rule the models can learn; no matched recorded-event validation; invented environmental attributes and limited hydrology; point-based demonstration zones; one-hour median lead time; few test events; possible model bias; false alarms and missed floods; no operational status. Educational university prototype. Predictions shown here must not replace official IMD, NDMA, DDMA, MoES or government emergency warnings.

**24. What is future work?**

Integrate licensed Delhi rainfall (IMD or other), obtain dated waterlogging reports and evaluate only where a defensible spatial/temporal match exists, use flood-extent polygons or terrain data, longer lead times, calibration, SHAP and other models.

**25. What did you use AI tools for?**

Claude was used for development support, debugging, tests, documentation and UI improvement; the declaration in the report lists the other tools the group used (students must confirm ChatGPT and Antigravity). All numbers come from code we executed.
