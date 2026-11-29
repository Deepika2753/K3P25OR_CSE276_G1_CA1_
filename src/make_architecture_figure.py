"""Draws the system-architecture figure used in the report/slides (no data, pure diagram)."""
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
from config import FIGS
fig, ax = plt.subplots(figsize=(11, 4.6)); ax.axis("off"); ax.set_xlim(0, 11); ax.set_ylim(0, 4.6)
def box(x, y, w, h, t, fc):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.04", fc=fc, ec="#30363d", lw=1.2)); ax.text(x + w / 2, y + h / 2, t, ha="center", va="center", fontsize=8.5, color="white")
def arr(x1, y1, x2, y2): ax.annotate("", (x2, y2), (x1, y1), arrowprops=dict(arrowstyle="->", color="#8b949e", lw=1.4))
row = 3.2
box(0.1, row, 1.9, 1.0, "REAL Open-Meteo\nrainfall/weather\n2021-2025", "#6e40c9"); box(2.4, row, 1.9, 1.0, "Validation &\nper-station past-only\nfeatures", "#1f6feb")
box(4.7, row, 1.9, 1.0, "Next-1 h rainfall\nHistGradientBoosting\n(+ persistence)", "#1f6feb"); box(7.0, row, 1.9, 1.0, "Heavy-rain threshold\nalarm (baseline)\n3 h ≥ validation threshold", "#9e6a03")
box(9.3, row, 1.6, 1.0, "NRSC/ISRO maps\n12-13 Jul 2023\nreal case study", "#484f58")
for x in (2.0, 4.3, 6.6): arr(x, row + 0.5, x + 0.4, row + 0.5)
box(2.4, 1.7, 2.3, 1.0, "Logistic Regression\n+ Random Forest\n(inundation prob.)", "#238636"); box(5.1, 1.7, 2.3, 1.0, "Graded alert\nLOW / MODERATE /\nHIGH / SEVERE", "#da3633"); box(7.8, 1.7, 3.1, 1.0, "Evaluation: P/R/F1, ROC-AUC,\nconfusion matrix, zone IoU,\nlead time, FP/FN analysis", "#238636")
arr(5.65, row, 3.5, 2.7); arr(4.7, 2.2, 5.1, 2.2); arr(7.4, 2.2, 7.8, 2.2)
box(0.1, 0.2, 3.4, 0.9, "Saved artefacts: models/*.joblib,\nresults/metrics.json, data/cleaned/*", "#484f58"); box(3.9, 0.2, 3.4, 0.9, "Streamlit app: FloodGuard NW India\n(8 pages, Windows local)", "#1f6feb"); box(7.7, 0.2, 3.2, 0.9, "City map of demonstration zones\n+ alert banner (HTML / PNG)", "#da3633")
arr(6.25, 1.7, 5.6, 1.1); arr(3.5, 0.65, 3.9, 0.65); arr(7.3, 0.65, 7.7, 0.65)
fig.patch.set_facecolor("#0e1117"); plt.savefig(FIGS / "architecture.png", dpi=150, facecolor="#0e1117", bbox_inches="tight")
