"""Checks that README, report (docx + PDF text), slides and result files all show the same numbers as results/metrics.json."""
import json, re, sys, subprocess
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / "src"))
import pandas as pd
from docx import Document
from pptx import Presentation
M = json.loads((ROOT / "results/metrics.json").read_text()); CMP = pd.read_csv(ROOT / "results/model_comparison.csv")
doc = Document(ROOT / "report/K3P25OR_CSE276_G1_CA1_Report.docx")
rep = " ".join(p.text for p in doc.paragraphs) + " " + " ".join(c.text for t in doc.tables for r in t.rows for c in r.cells)
pdf = subprocess.run(["pdftotext", str(ROOT / "report/K3P25OR_CSE276_G1_CA1_Report.pdf"), "-"], capture_output=True, text=True).stdout
prs = Presentation(ROOT / "presentation/K3P25OR_CSE276_G1_CA1_Slides.pptx"); sl = []
for s in prs.slides:
    for sh in s.shapes:
        if sh.has_text_frame: sl.append(sh.text_frame.text)
        if sh.has_table: sl += [c.text for r in sh.table.rows for c in r.cells]
slides = " ".join(sl); readme = (ROOT / "README.md").read_text(encoding="utf-8")
f3 = lambda x: f"{x:.3f}"; ok = True
def need(label, val, *targets):
    global ok
    for name, txt in targets:
        good = val in txt; ok &= good
        if not good: print(f"MISMATCH {label}: '{val}' not found in {name}")
R = ("README", readme); D = ("report docx", rep); P = ("report PDF", pdf); S = ("slides", slides)
for key, name in (("baseline_threshold_alarm", None), ("logreg", None), ("random_forest", None)):
    m = M["baseline_threshold_alarm"]["test"] if key == "baseline_threshold_alarm" else M["classifiers"][key]["test"]; k = "threshold_baseline" if key == "baseline_threshold_alarm" else key
    for met in ("precision", "recall", "f1"): need(f"{key} {met}", f3(m[met]), R, D, P, S)
    need(f"{key} roc_auc", f3(m["roc_auc"]), R, D, P); need(f"{key} accuracy", f"{m['accuracy']:.4f}", R, D, P)
    need(f"{key} IoU", f3(M["zone_iou"][k]["pooled_IoU"]), R, D, P, S); need(f"{key} events", f"{M['lead_time'][k]['events_detected']}/{M['lead_time'][k]['n_events']}", R, D, S)
    need(f"{key} confusion", str(m["confusion_matrix"]), R)
rf = M["rain_forecast"]
for v in (rf["persistence"]["test"]["MAE"], rf["persistence"]["test"]["RMSE"], rf["test"]["MAE"], rf["test"]["RMSE"]): need("rain MAE/RMSE", f3(v), R, D, P)
need("threshold mm", f"{M['heavy_rain_threshold']['selected_mm_3h']:.1f}", R, D, S); need("lead time median", f"{M['lead_time']['random_forest']['lead_time_h_median']:.0f} h", R, D, S)
need("split rows", f"{M['split']['train_rows']:,}", R, D); need("RF decision threshold", f"{M['alert_levels']['t']:.3f}", R, D)
sp = M["split"]
for k in ("train_rows", "val_rows", "test_rows"): need(k, f"{sp[k]:,}", R, D)
need("flood rows", f"{M['validation']['flood_rows']:,}", R, D, S); need("test positives", str(sp["test_pos"]), R, D); need("val positives", str(sp["val_pos"]), D)
need("zone count wording", "12 demonstration zones", R, S); 
from config import EDU_DISCLAIMER, ZONE_DISCLAIMER, SYNTH_LABEL
norm = lambda t: re.sub(r"\s+", " ", t.replace("\u201c", "").replace("\u201d", ""))
for name, txt in (("README", readme), ("report docx", rep), ("slides", slides)):
    for lab, c in (("EDU disclaimer", EDU_DISCLAIMER), ("zone disclaimer", ZONE_DISCLAIMER), ("synthetic label", SYNTH_LABEL)):
        good = norm(c) in norm(txt); ok &= good
        if not good: print(f"MISMATCH {lab} missing in {name}")
nbtxt = {}
for nb in ("01_eda", "02_model_training", "03_evaluation"):
    j = json.loads((ROOT / f"notebooks/{nb}.ipynb").read_text()); nbtxt[nb] = " ".join("".join(o.get("text", [])) + json.dumps(o.get("data", {}).get("text/plain", "")) for c in j["cells"] if c["cell_type"] == "code" for o in c.get("outputs", []))
for nb, t in nbtxt.items():
    for lab, c in (("synthetic label", SYNTH_LABEL), ("zone disclaimer", ZONE_DISCLAIMER), ("EDU disclaimer", EDU_DISCLAIMER)):
        if nb != "03_evaluation" or lab == "synthetic label": pass
    good = SYNTH_LABEL in t and ZONE_DISCLAIMER in t and EDU_DISCLAIMER in t; ok &= good
    if not good: print("MISMATCH notebook disclaimers:", nb)
for lab, v in (("RF f1", M["classifiers"]["random_forest"]["test"]["f1"]), ("LR f1", M["classifiers"]["logreg"]["test"]["f1"]), ("baseline f1", M["baseline_threshold_alarm"]["test"]["f1"])):
    good = f"{v:.4f}" in nbtxt["03_evaluation"]; ok &= good
    if not good: print("MISMATCH notebook 03 missing", lab, f"{v:.4f}")
# result files agree with metrics.json
for r in CMP.itertuples():
    k = {"Rainfall-threshold baseline": M["baseline_threshold_alarm"]["test"], "Logistic Regression": M["classifiers"]["logreg"]["test"], "Random Forest": M["classifiers"]["random_forest"]["test"]}[r.model]
    good = abs(r.f1 - k["f1"]) < 1e-12 and abs(r.roc_auc - k["roc_auc"]) < 1e-12 and [[r.TN, r.FP], [r.FN, r.TP]] == k["confusion_matrix"]; ok &= good
    if not good: print("MISMATCH model_comparison.csv vs metrics.json:", r.model)
print("CONSISTENT: README, report (docx+PDF), slides and result files agree with results/metrics.json" if ok else "INCONSISTENCIES FOUND"); sys.exit(0 if ok else 1)
