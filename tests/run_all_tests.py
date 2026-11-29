"""Runs every automated test and prints PASS/FAIL per script (executed, not assumed)."""
import subprocess, sys
from pathlib import Path
T = Path(__file__).resolve().parent; res = {}
for name in ["test_no_leakage.py", "test_core_logic.py", "test_app_pages.py", "test_predictor_levels.py", "final_check.py", "consistency_check.py"]:
    r = subprocess.run([sys.executable, str(T / name)], capture_output=True, text=True); res[name] = r.returncode == 0
    print(("PASS " if res[name] else "FAIL ") + name)
    if r.returncode: print("\n".join(l for l in (r.stdout + r.stderr).splitlines() if "FAIL" in l or "MISMATCH" in l or "Error" in l)[:1500])
print("\nALL TEST SCRIPTS PASSED" if all(res.values()) else "\nSOME TEST SCRIPTS FAILED"); sys.exit(0 if all(res.values()) else 1)
