"""Headless smoke test: renders every page and fails on any exception."""
from pathlib import Path
from streamlit.testing.v1 import AppTest
APP = str(Path(__file__).resolve().parents[1] / "app" / "app.py")
PAGES = ["Dashboard", "Rainfall Forecast", "Flood / Inundation Predictor", "Inundation Map", "Model Performance",
         "Dataset Explorer", "AI Assistant", "About / Methodology"]
def run():
    ok = True
    for p in PAGES:
        at = AppTest.from_file(APP, default_timeout=120).run()
        at.sidebar.radio[0].set_value(p).run()
        status = "OK" if not at.exception else "FAIL: " + str([e.value for e in at.exception])
        ok &= not at.exception; print(f"{p:32s} {status}")
    at = AppTest.from_file(APP, default_timeout=120).run(); at.sidebar.radio[0].set_value("AI Assistant").run()
    for q, must in [("what is the lead time?", "lead"), ("why synthetic data?", "synthetic"), ("why is objective 2 partial?", "PARTIAL"), ("how did you avoid leakage?", "leakage"), ("why does persistence beat the AI model?", "persistence"), ("what is the disclaimer?", "must not replace")]:
        at.chat_input[0].set_value(q).run(); reply = [m.markdown[0].value for m in at.chat_message][-1] if at.chat_message else ""
        good = (must.lower() in reply.lower()) and not at.exception; ok &= good; print(("assistant OK   " if good else "assistant FAIL ") + q + " -> " + reply[:70])
    return ok
if __name__ == "__main__":
    import sys; sys.exit(0 if run() else 1)
