"""Clicks 'Predict Flood Risk' for each preset and checks LOW/MODERATE/HIGH/SEVERE are all reachable via the real UI."""
import sys; from pathlib import Path
from streamlit.testing.v1 import AppTest
APP = str(Path(__file__).resolve().parents[1] / "app" / "app.py")
EXPECT = {"LOW — light shower": "LOW", "MODERATE — building spell": "MODERATE", "HIGH — heavy spell, wet soil": "HIGH", "SEVERE — intense storm, wet soil": "SEVERE"}
def run():
    ok = True
    for preset, want in EXPECT.items():
        at = AppTest.from_file(APP, default_timeout=120).run(); at.sidebar.radio[0].set_value("Flood / Inundation Predictor").run()
        at.selectbox[0].set_value(preset).run()
        btn = [b for b in at.button if "Predict Flood Risk" in b.label][0]; btn.click().run()
        m = {x.label: x.value for x in at.metric}
        got = m.get("Risk level"); good = got == want and not at.exception; ok &= good
        print(f"{preset:36s} -> level={got} prob={m.get('Flood probability (RF)')} binary={m.get('Binary prediction')} {'OK' if good else 'FAIL'}")
    # user edit: change 'Rain now' to 0 etc. and re-predict
    at = AppTest.from_file(APP, default_timeout=120).run(); at.sidebar.radio[0].set_value("Flood / Inundation Predictor").run()
    at.selectbox[0].set_value("SEVERE — intense storm, wet soil").run()
    for n in at.number_input:
        if n.label.startswith("Rain t") or n.label.startswith("Rain now"): n.set_value(0.0)
    [b for b in at.button if "Predict Flood Risk" in b.label][0].click().run()
    m = {x.label: x.value for x in at.metric}; print("edited inputs (rain zeroed) ->", m.get("Risk level"), m.get("Flood probability (RF)"), "exc:", bool(at.exception))
    return ok
if __name__ == "__main__": sys.exit(0 if run() else 1)
