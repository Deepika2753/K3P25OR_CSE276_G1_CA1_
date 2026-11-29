# Synthetic Delhi Zone Flood-Risk Dataset (educational)

**SYNTHETIC EDUCATIONAL DATA. It contains no real observations and must not be used to claim real Delhi flood-prediction accuracy.**

Created for CSE276 (LPU, Section K3P25OR, Group G1) - project "Heavy Rainfall Early Warning and Urban Inundation Prediction" (SIH26071, MoES).

- Generator: `src/generate_data.py`, `numpy.random.default_rng(42)` (fully reproducible; re-running gives byte-identical CSVs).
- `synthetic_rainfall_hourly.csv`: 51,840 station-hours (5 virtual stations).
- `synthetic_flood_zone_hourly.csv`: 124,332 zone-hours (12 demonstration zones named after Delhi localities - not official administrative boundaries), 1.00% positive `flood_next1h`.
- Zones are DEMONSTRATION ZONES, not official administrative boundaries. Names are real localities used as labels; coordinates are approximate; elevation, drainage, imperviousness are **invented**.
- Flood label comes from a documented rule + noise, so models learn that rule.
- Suggested split (by year, chronological): train 2019-2020, validation 2021, test 2022.
- Columns: see `data_dictionary.csv`.
- Licence: **TO BE CHOSEN BY THE PROJECT OWNERS BEFORE UPLOAD** (none asserted here).
- Kaggle URL: ADD_AFTER_KAGGLE_UPLOAD
