"""Shared configuration for FloodGuard NW India (CSE276 CA1, K3P25OR G1)."""
from pathlib import Path

SEED = 42
ROOT = Path(__file__).resolve().parents[1]
DATA_RAW = ROOT / "data" / "raw"
DATA_CLEAN = ROOT / "data" / "cleaned"
KAGGLE = ROOT / "data" / "kaggle_upload"
RESULTS = ROOT / "results"
FIGS = RESULTS / "figures"
MAPS = RESULTS / "maps"
MODELS = ROOT / "models"
for p in (DATA_RAW, DATA_CLEAN, KAGGLE, FIGS, MAPS, MODELS):
    p.mkdir(parents=True, exist_ok=True)

SYNTH_LABEL = "Hybrid evaluation: REAL Open-Meteo rainfall/weather with synthetic educational inundation labels."
KAGGLE_PLACEHOLDER = "ADD_AFTER_KAGGLE_UPLOAD"
_kf = ROOT / "data" / "KAGGLE_URL.txt"          # written by: python src\set_kaggle_url.py <url>
KAGGLE_URL = _kf.read_text().strip() if _kf.exists() and _kf.read_text().strip() else KAGGLE_PLACEHOLDER

# Chronological split by season-year (monsoon Jun-Sep)
TRAIN_YEARS = [2021, 2022]
VAL_YEARS = [2023]
TEST_YEARS = [2024]
STRESS_YEAR = 2025
ALERT_LEVELS = ["LOW", "MODERATE", "HIGH", "SEVERE"]

# DEMONSTRATION ZONES (not official administrative zones): names are real Delhi localities used as labels, but ALL attributes
# (elevation, drainage, imperviousness) are invented for education.
ZONES = [
    # name, lat, lon, station, elevation_m, drainage_mm_h, impervious, low_lying
    ("Minto Bridge",   28.6329, 77.2208, "S_Central", 205, 22, 0.92, 1),
    ("ITO",            28.6289, 77.2410, "S_Central", 208, 28, 0.90, 0),
    ("Connaught Place",28.6315, 77.2167, "S_Central", 216, 35, 0.95, 0),
    ("Yamuna Bazar",   28.6628, 77.2420, "S_East",    198, 18, 0.80, 1),
    ("Laxmi Nagar",    28.6304, 77.2773, "S_East",    200, 20, 0.88, 1),
    ("Mayur Vihar",    28.6089, 77.2973, "S_East",    201, 26, 0.78, 0),
    ("Rohini",         28.7380, 77.1170, "S_North",   218, 30, 0.70, 0),
    ("Pitampura",      28.7006, 77.1318, "S_North",   222, 32, 0.74, 0),
    ("Najafgarh",      28.6090, 76.9798, "S_West",    212, 15, 0.60, 1),
    ("Dwarka Sec-21",  28.5523, 77.0583, "S_West",    226, 34, 0.68, 0),
    ("Lajpat Nagar",   28.5677, 77.2433, "S_South",   224, 29, 0.86, 0),
    ("Okhla",          28.5355, 77.2830, "S_South",   200, 19, 0.82, 1),
]
STATIONS = ["S_Central", "S_East", "S_North", "S_West", "S_South"]

ZONE_TERM = "Demonstration zone"
ZONE_DISCLAIMER = "Demonstration zones — not official administrative boundaries."
PROBLEM_STATEMENT = ("Warnings are issued for rainfall but not for where water will actually stand, "
                     "so cities evacuate the wrong streets or none at all.")
OBJECTIVES = [
 "Build a warning system that forecasts heavy rainfall and converts it into a predicted inundation map with a graded alert.",
 "Produce a rainfall-to-inundation model with alert lead time and zone-level accuracy against recorded events.",
 "Report alert precision/recall on flood events, lead time, zone-level IoU.",
]
BASELINE_NAME = "Rainfall-threshold alarm"
DELIVERABLE = "City map with predicted inundation zones and alert banner."
RECORDED_EVENT_LIMIT = ("Recorded-event quantitative validation is limited to two NRSC/ISRO satellite flood products (12-13 July 2023). "
                        "They support a real-event case study but are not a dense labelled training set; classifier labels remain synthetic/derived.")

EDU_DISCLAIMER = ("Educational university prototype. Predictions shown here must not replace official IMD, NDMA, DDMA, MoES or government emergency warnings.")
SYNTH_WHY = ("Real Open-Meteo historical rainfall/weather is integrated for 2021-2025. Synthetic educational inundation labels and invented zone attributes "
             "are retained because the two available NRSC flood maps do not provide a dense hourly labelled training set across all demonstration zones.")
REAL_RAIN_STATEMENT = ("Real historical/reanalysis weather from Open-Meteo at approximately 28.5764N, 77.1868E is integrated for 2021-2025. "
                       "The downloaded file reports GMT timestamps; the pipeline keeps them in UTC for modelling and converts NRSC event times from IST to UTC for matching.")
