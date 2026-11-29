"""Usage: python src\\set_kaggle_url.py https://www.kaggle.com/datasets/<owner>/<slug>
Stores the REAL Kaggle URL you obtained after manual upload, then regenerates README, dataset README, report and slides."""
import sys, subprocess, shutil
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
if len(sys.argv) != 2 or not sys.argv[1].startswith("http"): sys.exit("Give the full Kaggle URL (starting with http).")
(ROOT / "data" / "KAGGLE_URL.txt").write_text(sys.argv[1].strip() + "\n")
run = lambda *a, **k: subprocess.run(a, cwd=k.get("cwd", ROOT), check=False)
run(sys.executable, "src/make_readme.py"); run(sys.executable, "src/prepare_kaggle.py"); run(sys.executable, "report/build_report.py")
print("Report .docx rebuilt" + (" and PDF re-exported." if shutil.which("soffice") else ". Re-export the PDF from Word (File > Save As > PDF); soffice not found."))
if shutil.which("node"): run("node", "build_slides.js", cwd=ROOT / "presentation"); print("Slides rebuilt.")
else: print("Node.js not found: slides not rebuilt (edit slide 5 text by hand).")
