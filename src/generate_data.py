"""Reproducible SYNTHETIC EDUCATIONAL data (seed 42).
 1) hourly rainfall for 5 virtual stations, monsoon (Jun-Sep) 2019-2022
 2) zone-hour flood table for 12 DEMONSTRATION ZONES named after Delhi localities (not official zones; attributes invented)
No real observations are used or implied."""
import numpy as np, pandas as pd
from config import *

def gen_rain(rng):
    frames = []
    for yr in range(2019, 2023):
        idx = pd.date_range(f"{yr}-06-15", f"{yr}-09-30 23:00", freq="h")
        n = len(idx)
        # regional storm process: Markov wet/dry with gamma intensity, diurnal bump
        reg = np.zeros(n); wet = False; k = 0
        hour = idx.hour.values
        while k < n:
            if wet:
                dur = int(rng.integers(1, 9)); amp = rng.gamma(1.1, 5.0) * (1 + 3 * (rng.random() < 0.06))
                prof = np.sin(np.linspace(0.15, np.pi - 0.15, dur)) * amp
                reg[k:k+dur] += prof[: n-k]; k += dur; wet = False
            else:
                k += int(rng.integers(2, 40))
                wet = True if rng.random() < 0.85 else False
                if k < n and 14 <= hour[min(k, n-1)] <= 22 and rng.random() < 0.3: wet = True
        for s in STATIONS:
            local = np.clip(rng.normal(1.0, 0.35, n), 0.2, None) * (rng.random(n) < 0.85)
            shift = int(rng.integers(0, 2))
            r = np.roll(reg, shift) * local
            r = np.where(r < 0.2, 0.0, r)
            frames.append(pd.DataFrame({"timestamp": idx, "station": s, "rain_mm": r.round(2)}))
    df = pd.concat(frames, ignore_index=True)
    return df.sort_values(["station", "timestamp"]).reset_index(drop=True)

def add_rain_features(df):
    """Past/current-only features, computed PER STATION (never mixing stations)."""
    df = df.sort_values(["station", "timestamp"]).copy()
    g = df.groupby("station")["rain_mm"]
    for l in (1, 2, 3, 6):
        df[f"rain_lag{l}"] = g.shift(l)
    for w in (3, 6, 12, 24):
        df[f"rain_sum{w}h"] = g.transform(lambda s: s.rolling(w, min_periods=1).sum())
    df["rain_max6h"] = g.transform(lambda s: s.rolling(6, min_periods=1).max())
    # antecedent precipitation index (exponential decay, daily-like k=0.97/h)
    def api(s):
        out = np.zeros(len(s)); a = 0.0
        for i, v in enumerate(s.values): a = 0.97 * a + v; out[i] = a
        return pd.Series(out, index=s.index)
    df["api"] = g.transform(api)
    df["hour"] = df.timestamp.dt.hour
    df["doy"] = df.timestamp.dt.dayofyear
    df["target_rain_next1h"] = g.shift(-1)   # TARGET only, never an input
    return df

def gen_flood(rain, rng):
    zdf = pd.DataFrame(ZONES, columns=["zone", "lat", "lon", "station", "elevation_m",
                                       "drainage_mm_h", "impervious", "low_lying"])
    zdf["zone_id"] = range(len(zdf))
    rf = add_rain_features(rain)
    d = rf.merge(zdf, on="station")
    d = d.sort_values(["zone_id", "timestamp"]).reset_index(drop=True)
    # latent inundation depth (cm): excess of recent rain over drainage, amplified by
    # imperviousness, low-lying terrain and soil wetness; plus noise. SYNTHETIC rule.
    excess = (d.rain_sum3h / 3 * (0.5 + d.impervious) - 0.40 * d.drainage_mm_h)
    wet = 1 + d.api / 60
    depth = np.maximum(excess, 0) * wet * (1 + 0.5 * d.low_lying) * 1.6
    depth = depth + rng.normal(0, 1.2, len(d)) * (depth > 0.5)
    d["depth_cm"] = np.clip(depth, 0, None).round(2)
    d["flood_now"] = (d.depth_cm >= 5).astype(int)          # synthetic inundation state
    g = d.groupby("zone_id")["flood_now"]
    d["flood_next1h"] = g.shift(-1)                          # TARGET: state at t+1
    d["year"] = d.timestamp.dt.year
    d["data_origin"] = "SYNTHETIC EDUCATIONAL DATA"
    return d.dropna(subset=["flood_next1h", "target_rain_next1h", "rain_lag6"]).reset_index(drop=True)

if __name__ == "__main__":
    rng = np.random.default_rng(SEED)
    rain = gen_rain(rng)
    rain.assign(data_origin="SYNTHETIC EDUCATIONAL DATA").to_csv(DATA_RAW / "synthetic_rainfall_hourly.csv", index=False)
    flood = gen_flood(rain, rng)
    flood["flood_next1h"] = flood.flood_next1h.astype(int)
    flood.to_csv(DATA_RAW / "synthetic_flood_zone_hourly.csv", index=False)
    print("rain rows", len(rain), "| flood rows", len(flood), "| flood_next1h rate", round(flood.flood_next1h.mean(), 4))
    print(flood.groupby("year").flood_next1h.agg(["size", "sum"]))
    print(flood.groupby("zone").flood_next1h.sum().sort_values())
