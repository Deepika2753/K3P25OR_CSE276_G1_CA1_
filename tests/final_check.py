"""Final compliance check. Run from anywhere: python tests/final_check.py"""
import json, re, sys, subprocess, shutil
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / "src"))
from config import *
res = []
def chk(name, ok, extra=""): res.append(ok); print(("PASS " if ok else "FAIL ") + name + (" — " + extra if extra else ""))
norm = lambda t: re.sub(r"\s+", " ", t.replace("\u201c", '"').replace("\u201d", '"'))
for d in ["app", "data", "notebooks", "presentation", "report", "results", "src"]: chk(f"folder {d}/", (ROOT / d).is_dir())
for f in ["README.md", "requirements.txt", "report/K3P25OR_CSE276_G1_CA1_Report.pdf", "presentation/K3P25OR_CSE276_G1_CA1_Slides.pptx", "run_pipeline.bat", "run_app.bat", "data/DATA_SOURCES.md"]: chk(f"file {f}", (ROOT / f).exists())
readme = norm((ROOT / "README.md").read_text(encoding="utf-8"))
from streamlit.testing.v1 import AppTest   # app text is checked as RENDERED (About page + Dashboard), not as source
_at = AppTest.from_file(str(ROOT / "app/app.py"), default_timeout=120).run(); _at.sidebar.radio[0].set_value("About / Methodology").run()
app = norm(" ".join(m.value for m in _at.markdown)); _at.sidebar.radio[0].set_value("Dashboard").run(); app += norm(" ".join(m.value for m in _at.markdown) + " ".join(c.value for c in _at.caption))
chk("About page renders without exception", not _at.exception)
from docx import Document
doc = Document(ROOT / "report/K3P25OR_CSE276_G1_CA1_Report.docx"); dtxt = norm("\n".join(p.text for p in doc.paragraphs))
from pptx import Presentation
prs = Presentation(ROOT / "presentation/K3P25OR_CSE276_G1_CA1_Slides.pptx"); ptxt = norm(" ".join(sh.text_frame.text for sl in prs.slides for sh in sl.shapes if sh.has_text_frame))
for i, o in enumerate(OBJECTIVES, 1):
    chk(f"objective {i} verbatim in README/report/slides/app-about", all(norm(o) in t for t in (readme, dtxt, ptxt, app)))
chk("official problem statement in README/report/app", all(PROBLEM_STATEMENT in t for t in (readme, dtxt, app)))
M = json.loads((ROOT / "results/metrics.json").read_text()); cmp = __import__("pandas").read_csv(ROOT / "results/model_comparison.csv")
chk("baseline + LR + RF in model_comparison.csv", len(cmp) == 3 and cmp.model.str.contains("baseline").any())
chk("metrics include accuracy/precision/recall/f1/roc_auc/confusion", all(k in M["classifiers"]["random_forest"]["test"] for k in ["accuracy", "precision", "recall", "f1", "roc_auc", "confusion_matrix"]))
for nb in ["01_eda", "02_model_training", "03_evaluation"]:
    j = json.loads((ROOT / f"notebooks/{nb}.ipynb").read_text()); errs = [o for c in j["cells"] if c["cell_type"] == "code" for o in c.get("outputs", []) if o["output_type"] == "error"]
    chk(f"notebook {nb} exists, executed, no errors", not errs and any(c.get("outputs") for c in j["cells"] if c["cell_type"] == "code"))
heads = [p.text.strip() for p in doc.paragraphs if p.style.name.startswith("Heading")]
want = ["1. Introduction", "1.1 Background and Motivation", "1.2 Problem Statement", "1.3 Source of the Problem", "1.4 Who Benefits", "2. Objectives", "3. Related Work", "4. Dataset", "4.1 Source and Licence", "4.2 Description", "4.3 Exploratory Data Analysis", "4.4 Preprocessing", "5. Methodology", "5.1 Overall Approach", "5.2 Baseline", "5.3 Proposed Method", "5.4 Syllabus Mapping", "6. Implementation", "6.1 Tools and Libraries", "6.2 System Architecture", "6.3 Demo / User Interface", "6.4 How to Run", "7. Results and Evaluation", "7.1 Evaluation Setup", "7.2 Results Against the Baseline", "7.3 Error Analysis", "7.4 Discussion", "8. Limitations and Ethical Considerations", "9. Conclusion and Future Work", "References", "Appendix A: Individual Contribution", "Appendix B: Code Repository and Folder Structure", "Appendix C: Additional Results"]
chk("report headings exactly match template order", heads == want, "" if heads == want else str(set(want) ^ set(heads)))
txts = [p.text.strip() for p in doc.paragraphs]; chk("Declaration and Abstract present before chapter 1", "Declaration" in txts and "Abstract" in txts and txts.index("Declaration") < txts.index("Abstract"))
s0 = doc.sections[0]; chk("A4 page, 1-inch margins", abs(s0.page_width.cm - 21.0) < 0.05 and abs(s0.page_height.cm - 29.7) < 0.05 and all(abs(getattr(s0, a).inches - 1) < 0.01 for a in ["left_margin", "right_margin", "top_margin", "bottom_margin"]))
body = [p for p in doc.paragraphs if len(p.text) > 200]; chk("body paragraphs TNR 12 pt, 1.5 spacing", all(p.paragraph_format.line_spacing == 1.5 and all(r.font.name == "Times New Roman" and r.font.size.pt == 12 for r in p.runs) for p in body))
chk("AI tool declaration mentions Claude + editable list for ChatGPT/Antigravity", "Claude" in dtxt and "Use of AI tools" in dtxt and "ChatGPT" in dtxt and "Antigravity" in dtxt)
chk("no invented Kaggle URL (placeholder only)", not re.search(r"kaggle\.com/(datasets|code)", dtxt + readme + app) and KAGGLE_URL in readme)
chk("synthetic label present everywhere", all(SYNTH_LABEL in t for t in (readme, dtxt, ptxt, app)))
chk("recorded-event limitation statement in README/report/app", all(RECORDED_EVENT_LIMIT in t for t in (readme, dtxt, app)))
chk("demonstration-zone disclaimer in README/report/app", all(ZONE_DISCLAIMER in t for t in (readme, dtxt, app)))
chk("slides count 8-10", 8 <= len(prs.slides) <= 10, str(len(prs.slides)))
pdf = ROOT / "report/K3P25OR_CSE276_G1_CA1_Report.pdf"
if shutil.which("soffice") and shutil.which("pdftotext"):
    subprocess.run(["soffice", "--headless", "--convert-to", "pdf", "--outdir", "/tmp/rc", str(ROOT / "report/K3P25OR_CSE276_G1_CA1_Report.docx")], capture_output=True)
    p = Path("/tmp/rc/K3P25OR_CSE276_G1_CA1_Report.pdf"); n = int(re.search(r"Pages:\s+(\d+)", subprocess.run(["pdfinfo", str(p)], capture_output=True, text=True).stdout).group(1)); first = last = None
    for i in range(1, n + 1):
        t = subprocess.run(["pdftotext", "-f", str(i), "-l", str(i), str(p), "-"], capture_output=True, text=True).stdout
        if first is None and "1.1 Background" in t: first = i
        if "Appendix A: Individual Contribution" in t: last = i
    chk("report Ch.1–References length 12–20 pages", 12 <= last - first <= 20, f"{last-first} pages")

# ---- abstract, title page, references
ai = txts.index("Abstract"); abs_par = [t for t in txts[ai + 1:ai + 6] if len(t) > 200][0]; nw = len(abs_par.split())
chk("abstract 150-250 words, single paragraph, contains key numbers", 150 <= nw <= 250 and f"{M['classifiers']['random_forest']['test']['f1']:.3f}" in abs_par and "baseline" in abs_par, f"{nw} words")
title_pdf = " ".join(txts[:30]) + " " + " ".join(c.text for c in doc.tables[0].rows[1].cells) + " " + " ".join(c.text for c in doc.tables[0].rows[2].cells)
need_t = ["Heavy Rainfall Early Warning and Urban Inundation Prediction", "CSE276", "K3P25OR", "G1", "Aditi", "Deepika", "12510057", "RK3P25ORB64", "12519640", "RK3P25ORB32", "SIH26071", "Ministry of Earth Sciences (MoES)", "Smart India Hackathon 2026"]
chk("title page fields complete", all(x in title_pdf for x in need_t), str([x for x in need_t if x not in title_pdf]))
chk("instructor/date left as placeholders (not invented)", "[name to be added by the group]" in dtxt and "[to be added by the group]" in dtxt)
chk("AI declaration lists Claude, ChatGPT, Antigravity and is not 'None'", all(x in dtxt for x in ("Claude", "ChatGPT", "Antigravity")) and "AI tools: None" not in dtxt)
ri = [i for i, t in enumerate(txts) if t == "References"][0]; refs = [t for t in txts[ri + 1:] if re.match(r"^\[\d+\] ", t)]; refs = refs[:len(refs)]
body_before = " ".join(txts[:ri]); cited = set(int(n) for grp in re.findall(r"\[([\d, ]+)\]", body_before) for n in re.findall(r"\d+", grp))
nums = [int(re.match(r"^\[(\d+)\]", t).group(1)) for t in refs]
chk("IEEE numbered references: sequential, every cited number exists, every entry cited", nums == list(range(1, len(nums) + 1)) and cited <= set(nums) and set(nums) <= cited, f"{len(nums)} refs; uncited={sorted(set(nums)-cited)}; missing={sorted(cited-set(nums))}")
cap_f = [t for t in txts if re.match(r"^Fig\. \d+\. ", t)]; cap_t = [t for t in txts if re.match(r"^TABLE \d+\. ", t)]
chk("figures and tables numbered sequentially with captions", [int(re.match(r"^Fig\. (\d+)", t).group(1)) for t in cap_f] == list(range(1, len(cap_f) + 1)) and [int(re.match(r"^TABLE (\d+)", t).group(1)) for t in cap_t] == list(range(1, len(cap_t) + 1)), f"{len(cap_f)} figs, {len(cap_t)} tables")
chk("screenshots marked STUDENT ACTION REQUIRED", dtxt.count("[STUDENT ACTION REQUIRED]") == 5)
import zipfile
chk("DATA_SOURCES.md, VIVA_QA.md, FINAL_SUBMISSION_AUDIT.md exist", all((ROOT / f).exists() for f in ["data/DATA_SOURCES.md", "presentation/VIVA_QA.md", "FINAL_SUBMISSION_AUDIT.md"]))
chk("Kaggle package has dataset + dictionary + README", all((ROOT / "data/kaggle_upload" / f).exists() for f in ["synthetic_flood_zone_hourly.csv", "synthetic_rainfall_hourly.csv", "data_dictionary.csv", "README.md"]))

aud = (ROOT / "FINAL_SUBMISSION_AUDIT.md").read_text(encoding="utf-8"); st_ = [l.split("|")[3].strip() for l in aud.splitlines() if re.match(r"^\| \d+ \|", l)]
chk("audit file: statuses limited to PASS / PARTIAL / FAIL / STUDENT ACTION REQUIRED", len(st_) > 40 and set(st_) <= {"PASS", "PARTIAL", "FAIL", "STUDENT ACTION REQUIRED"}, f"{len(st_)} rows")
print("\nALL PASSED" if all(res) else "\nSOME CHECKS FAILED"); sys.exit(0 if all(res) else 1)
