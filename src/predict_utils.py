"""Shared single-scenario prediction logic (used by the app and by tests)."""
import numpy as np, pandas as pd, joblib
from config import MODELS, ZONES

def load_models():
    f = joblib.load(MODELS / "flood_models.joblib"); r = joblib.load(MODELS / "rain_forecaster.joblib"); return f, r

def level_of(p, t):
    return "LOW" if p < 0.5 * t else "MODERATE" if p < t else "HIGH" if p < t + (1 - t) / 2 else "SEVERE"

def build_row(h, s12, s24, api, hour, zone_name):
    """h = hourly rain [t, t-1, ..., t-6] (mm). Sums are clipped so s6<=s12<=s24 (physical consistency)."""
    z = next(z for z in ZONES if z[0] == zone_name)
    s6 = sum(h[:6]); s12 = max(s12, s6); s24 = max(s24, s12)
    row = {"rain_mm": h[0], "rain_lag1": h[1], "rain_lag2": h[2], "rain_lag3": h[3], "rain_lag6": h[6], "rain_sum3h": sum(h[:3]), "rain_sum6h": s6,
           "rain_sum12h": s12, "rain_sum24h": s24, "rain_max6h": max(h[:6]), "api": api, "hour": hour}
    return row, z

def predict(FM, RM, h, s12, s24, api, hour, zone_name):
    row, z = build_row(h, s12, s24, api, hour, zone_name)
    fc = float(np.clip(RM["model"].predict(pd.DataFrame([row])[RM["features"]])[0], 0, None))
    row["rain_fc_next1h"] = fc; row.update(elevation_m=z[4], drainage_mm_h=z[5], impervious=z[6], low_lying=z[7])
    X = pd.DataFrame([row])[FM["features"]]
    t = FM["thresholds"]["random_forest"]
    p_rf = float(FM["random_forest"].predict_proba(X)[0, 1]); p_lr = float(FM["logreg"].predict_proba(X)[0, 1])
    heavy = row["rain_sum3h"] >= FM["heavy_rain_3h_mm"]
    return dict(row=row, X=X, fc=fc, p_rf=p_rf, p_lr=p_lr, binary=int(p_rf >= t), level=level_of(p_rf, t), heavy=bool(heavy), thr=t)

# Predictor presets (all Najafgarh demonstration zone). Values come from a rain profile scaled by `scale`.
PRESET_SPECS = {"LOW — light shower": (0.5, 10), "MODERATE — building spell": (7.5, 25), "HIGH — heavy spell, wet soil": (8.0, 60), "SEVERE — intense storm, wet soil": (14.0, 60)}
def preset_inputs(name):
    scale, api = PRESET_SPECS[name]; h = [round(scale * f, 1) for f in (1, .8, .6, .4, .2, .1, 0)]
    return dict(h=h, s12=round(sum(h) * 1.3, 1), s24=round(sum(h) * 1.6 + 10, 1), api=float(api), hour=17, zone="Najafgarh")

# ---- occlusion-style contributing factors (vectorised: X may have many rows) ----
_QUIET = {"rain_mm": 0, "rain_lag1": 0, "rain_lag2": 0, "rain_lag3": 0, "rain_lag6": 0, "rain_sum3h": 0, "rain_sum6h": 0, "rain_sum12h": 0,
          "rain_sum24h": 0, "rain_max6h": 0, "api": 0, "rain_fc_next1h": 0}
_REF = {"drainage_mm_h": 40, "impervious": 0.5, "low_lying": 0, "elevation_m": 230}
FACTOR_GROUPS = {"Current/recent hourly rain": ["rain_mm", "rain_lag1", "rain_lag2", "rain_lag3", "rain_lag6", "rain_max6h"],
                 "3h-6h accumulation": ["rain_sum3h", "rain_sum6h"], "12h-24h accumulation": ["rain_sum12h", "rain_sum24h"],
                 "Soil wetness (antecedent)": ["api"], "Forecast next-hour rain": ["rain_fc_next1h"],
                 "Poor drainage capacity": ["drainage_mm_h"], "Imperviousness": ["impervious"], "Low-lying terrain": ["low_lying", "elevation_m"]}
def contributions(FM, X):
    """Change in RF flood probability when a factor group is replaced by a neutral value (positive = raises risk). Descriptive, not causal."""
    base = FM["random_forest"].predict_proba(X)[:, 1]; out = {}
    for g, fs in FACTOR_GROUPS.items():
        X2 = X.copy()
        for f in fs: X2[f] = _QUIET[f] if f in _QUIET else _REF[f]
        out[g] = base - FM["random_forest"].predict_proba(X2)[:, 1]
    return pd.DataFrame(out, index=X.index)
