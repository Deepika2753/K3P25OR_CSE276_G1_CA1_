"""Re-exports the static map files (HTML + PNG) from results/peak_event_snapshot.csv WITHOUT retraining or touching metrics.
Used after a colour/style change in map_utils.py. Same inputs as the pipeline's map step."""
import json
import pandas as pd
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from config import *
from map_utils import build_map, COL
M = json.loads((RESULTS / "metrics.json").read_text()); peak_t = M["peak_snapshot"]["timestamp"]; snap = pd.read_csv(RESULTS / "peak_event_snapshot.csv")
build_map(snap, f"peak test hour {peak_t} [MODEL PREDICTIONS, SYNTHETIC DATA]").write_html(MAPS / "delhi_inundation_map.html", include_plotlyjs=True)
top = snap.sort_values("p_rf", ascending=False).iloc[0]
fig, ax = plt.subplots(figsize=(8.5, 7.5)); ax.scatter(snap.lon, snap.lat, s=snap.p_rf * 1500 + 120, c=snap.alert_level.map(COL), edgecolor="w", alpha=.9)
for r in snap.itertuples(): ax.annotate(f"{r.zone}\n{r.alert_level} {r.p_rf*100:.0f}%", (r.lon, r.lat), xytext=(6, 6), textcoords="offset points", fontsize=7)
ax.set_title(f"{top.alert_level} ALERT - highest risk: {top.zone}\nDelhi demonstration zones @ {peak_t} [MODEL PREDICTIONS - SYNTHETIC EDUCATIONAL DATA]", color="white" if top.alert_level == "SEVERE" else "black", backgroundcolor=COL[top.alert_level], fontsize=10)
ax.set_xlabel("lon\n" + ZONE_DISCLAIMER); ax.set_ylabel("lat"); ax.grid(True); plt.savefig(MAPS / "delhi_inundation_map.png", dpi=130); print("maps re-exported")
