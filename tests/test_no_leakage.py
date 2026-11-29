"""Checks: features use only past values (per station) and splits are chronological and disjoint."""
import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import numpy as np, pandas as pd
from config import *
import generate_data as gd
def test():
    r = pd.read_csv(DATA_RAW / "real_rainfall_hourly.csv", parse_dates=["timestamp"])
    f = gd.add_rain_features(r[["timestamp", "station", "rain_mm"]])
    for s, g in f.groupby("station"):
        g = g.reset_index(drop=True)
        assert np.allclose(g.rain_lag1.iloc[1:], g.rain_mm.iloc[:-1]), "lag1 wrong"
        assert np.allclose(g.target_rain_next1h.iloc[:-1], g.rain_mm.iloc[1:]), "target must be next hour"
        # rolling sum at t must equal manual sum of values t-2..t only (no future)
        i = 500; assert abs(g.rain_sum3h.iloc[i] - g.rain_mm.iloc[i-2:i+1].sum()) < 1e-6
    fl = pd.read_csv(DATA_CLEAN / "flood_features.csv", parse_dates=["timestamp"])
    tr, va, te = [fl[fl.year.isin(y)].timestamp for y in (TRAIN_YEARS, VAL_YEARS, TEST_YEARS)]
    assert tr.max() < va.min() and va.max() < te.min(), "splits not chronological"
    assert len(fl) >= 10000 and fl.duplicated(["zone_id", "timestamp"]).sum() == 0
    print("leakage/split tests passed; rows:", len(fl))
if __name__ == "__main__": test()
