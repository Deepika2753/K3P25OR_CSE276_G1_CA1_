"""FloodGuard NW India - Streamlit app (CSE276 CA1, K3P25OR G1).
Hybrid evaluation: real Open-Meteo rainfall/weather + synthetic/derived inundation labels."""
import json, sys, re
from pathlib import Path
import numpy as np, pandas as pd
import streamlit as st
import plotly.express as px, plotly.graph_objects as go
import joblib

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from config import *
from map_utils import build_map
import predict_utils as PU

st.set_page_config(page_title="FloodGuard NW India", page_icon="🌧️", layout="wide")
import ui
from ui import LEVEL_COL as COL
ui.inject()
MSG = {"LOW": "No significant inundation expected. Continue routine monitoring.",
       "MODERATE": "Watch: localized waterlogging possible in low-lying roads. Stay updated.",
       "HIGH": "Warning: likely inundation in this zone. Avoid underpasses, prepare drainage crews.",
       "SEVERE": "Severe: inundation very likely. Avoid travel, activate emergency response."}
def tag(text, color=None):
    kind = {"SYNTHETIC EDUCATIONAL DATA": "synth", "USER INPUT": "user"}.get(text, "sim" if "REPLAY" in text or "SIMULATED" in text else "pred")
    return ui.pill(text, kind)
def banner(level, text): ui.banner(level, text)
def synth_note(): st.caption("⚠ " + SYNTH_LABEL + " Not proof of real Delhi flood-prediction accuracy.")

@st.cache_data
def load_metrics():
    p = ROOT / "results" / "metrics.json"; return json.loads(p.read_text()) if p.exists() else None
@st.cache_resource
def load_models():
    a, b = ROOT / "models" / "flood_models.joblib", ROOT / "models" / "rain_forecaster.joblib"
    if not (a.exists() and b.exists()):
        return (None, None)
    try:
        return joblib.load(a), joblib.load(b)
    except (ModuleNotFoundError, AttributeError, ValueError) as exc:
        st.error(
            "Saved-model compatibility error. Run run_pipeline.bat from the project folder "
            "to install the pinned scikit-learn version and regenerate the models. "
            f"Details: {exc}"
        )
        st.stop()
@st.cache_data
def load_csv(rel, **kw):
    p = ROOT / rel; return pd.read_csv(p, **kw) if p.exists() else None

@st.cache_data
def load_test_features():
    p = ROOT / "data" / "cleaned" / "flood_features.csv"
    if not p.exists(): return None
    d = pd.read_csv(p, parse_dates=["timestamp"]); return d[d.year.isin(TEST_YEARS)].set_index(["timestamp", "zone"])
M = load_metrics(); FM, RM = load_models()
if M is None or FM is None:
    st.error("Results/models not found. Run:  python src/generate_data.py  then  python src/run_pipeline.py"); st.stop()
THR = FM["thresholds"]["random_forest"]
def level_of(p, t=THR):
    return "LOW" if p < 0.5 * t else "MODERATE" if p < t else "HIGH" if p < t + (1 - t) / 2 else "SEVERE"
TP = load_csv("data/cleaned/test_predictions.csv", parse_dates=["timestamp"])

st.sidebar.markdown('<div style="font-size:1.35rem;font-weight:800;color:#e0f2fe">🌧️ FloodGuard</div><div style="color:#22d3ee;font-weight:700;letter-spacing:1px;margin:-4px 0 10px 0">NW INDIA</div>', unsafe_allow_html=True)
page = st.sidebar.radio("Navigate", ["Dashboard", "Rainfall Forecast", "Flood / Inundation Predictor", "Inundation Map",
                                     "Model Performance", "Dataset Explorer", "AI Assistant", "About / Methodology"])
st.sidebar.caption("⚠ " + EDU_DISCLAIMER); st.sidebar.markdown('<span class="pill pred">REAL RAINFALL</span> <span class="pill synth">DERIVED INUNDATION LABELS</span>', unsafe_allow_html=True); st.sidebar.caption(SYNTH_LABEL); st.sidebar.caption("CSE276 · LPU · K3P25OR · Group G1")

# ------------------------------------------------------------------ Dashboard
YN = lambda b: "YES" if b else "NO"
def zone_snapshot(ts):
    """All 12 demonstration zones at one replay hour: stored model predictions + occlusion factors computed with the stored RF model."""
    snap = TP[TP.timestamp == ts].copy(); feats = load_test_features(); snap["factors"] = "n/a"
    if feats is not None:
        X = feats.loc[[(ts, z) for z in snap.zone]][FM["features"]].reset_index(drop=True)
        C = PU.contributions(FM, X); top = [", ".join(f"{g} (+{v*100:.0f} pp)" for g, v in row.sort_values(ascending=False).head(3).items() if v > 0.005) or "no single dominant factor" for _, row in C.iterrows()]
        snap["factors"] = top
    return snap

if page == "Dashboard":
    ui.header("FloodGuard NW India", "AI-Based Heavy Rainfall Early Warning & Urban Inundation Prediction",
              [("REAL OPEN-METEO RAINFALL", "pred"), ("DERIVED INUNDATION LABELS", "synth"), ("MODEL PREDICTIONS", "pred")])
    ui.disclaimer(ZONE_DISCLAIMER + "  ·  " + SYNTH_LABEL)
    zones = [z[0] for z in ZONES]; c0, c1 = st.columns([1, 2])
    zsel = c0.selectbox("Demonstration zone", zones, index=zones.index("Najafgarh"))
    zd = TP[TP.zone == zsel].sort_values("timestamp").reset_index(drop=True)
    cand = zd[(zd.p_rf >= 0.02) | (zd.flood_next1h == 1)]; cand_ts = list(cand.timestamp) or list(zd.timestamp[:50])
    default = int(np.argmax(zd.set_index("timestamp").loc[cand_ts].p_rf.values))
    tsel = c1.selectbox("Replay hour (2024 held-out monsoon — hours with elevated model risk / derived inundation)", cand_ts, index=default)
    i = int(zd.index[zd.timestamp == tsel][0]); r = zd.iloc[i]; hist = zd.iloc[max(0, i - 24): i + 1]
    thr_mm = FM["heavy_rain_3h_mm"]; heavy = r.rain_sum3h >= thr_mm; lvl = r.alert_level; infl = int(r.pred_rf)
    ui.flow([("Rainfall history", f"{r.rain_sum3h:.1f} mm / 3 h", None), ("Rain forecast", f"{r.rain_fc_next1h:.1f} mm", None), ("Heavy-rain warning", YN(heavy), "#fb923c" if heavy else "#22c55e"),
             ("Flood probability", f"{r.p_rf*100:.0f} %", None), ("Inundation", YN(infl), "#ef4444" if infl else "#22c55e"), ("Alert", lvl, COL[lvl]), ("Map", "12 zones", None)])
    ui.banner(lvl, MSG[lvl], f"{zsel} · replay hour {tsel} (+1 h) · {SYNTH_LABEL}")
    k = st.columns(4)
    ui.kpi(k[0], "Selected demonstration zone", zsel, f"educational zone attributes · replay {tsel:%d %b %H:%M}")
    ui.kpi(k[1], "Rainfall · last 3 h", f"{r.rain_sum3h:.1f} mm", f"current hour {r.rain_mm:.1f} mm")
    ui.kpi(k[2], "Next-1-hour rainfall forecast", f"{r.rain_fc_next1h:.1f} mm", "AI rainfall model (gradient boosting)")
    ui.kpi(k[3], "Heavy-rainfall warning", YN(heavy), f"threshold: 3 h ≥ {thr_mm:.1f} mm", "#fb923c" if heavy else "#22c55e")
    k = st.columns(4)
    ui.kpi(k[0], "Flood probability", f"{r.p_rf*100:.1f} %", f"decision threshold {THR:.2f}", COL[lvl])
    ui.kpi(k[1], "Predicted inundation", YN(infl), "binary prediction", "#ef4444" if infl else "#22c55e")
    ui.kpi(k[2], "Graded alert level", lvl, "LOW · MODERATE · HIGH · SEVERE", COL[lvl])
    ui.kpi(k[3], "Active model", "Random Forest", f"vs rainfall-threshold baseline")
    ui.section("Rainfall history and forecast", "last 24 h before the replay hour · REAL Open-Meteo rainfall")
    g1, g2 = st.columns([3, 2])
    fig = go.Figure(); fig.add_bar(x=hist.timestamp, y=hist.rain_mm, name="Rainfall (mm/h)", marker_color="#22d3ee", opacity=.9)
    fig.add_scatter(x=hist.timestamp, y=hist.rain_sum3h, name="3-h total (mm)", line=dict(color="#a78bfa", width=2))
    fig.add_hline(y=thr_mm, line=dict(color="#fb923c", dash="dash"), annotation_text=f"heavy-rain threshold {thr_mm:.1f} mm / 3 h", annotation_font_color="#fb923c")
    fig.add_scatter(x=[tsel + pd.Timedelta(hours=1)], y=[r.rain_fc_next1h], mode="markers", name="Next-1 h forecast", marker=dict(size=13, color="#facc15", symbol="diamond", line=dict(color="#fff", width=1)))
    fig.update_layout(height=340, yaxis_title="mm"); g1.plotly_chart(fig, width="stretch")
    with g2:
        st.markdown('<div class="panel">', unsafe_allow_html=True); st.markdown("**Baseline vs AI at this hour**")
        t = pd.DataFrame({"Method": ["Rainfall-threshold alarm (baseline)", "Random Forest (AI)", "Derived inundation label (next hour)"], "Flood predicted?": [YN(r.p_base == 1), YN(infl), YN(r.flood_next1h == 1)]})
        st.dataframe(t, hide_index=True, width="stretch")
        rf_, bl_ = M["classifiers"]["random_forest"]["test"], M["baseline_threshold_alarm"]["test"]
        st.caption(f"Whole test season — F1: baseline {bl_['f1']:.2f} vs Random Forest {rf_['f1']:.2f}; recall {bl_['recall']:.2f} vs {rf_['recall']:.2f}. Full metrics: Model Performance. {SYNTH_LABEL}")
        st.markdown("</div>", unsafe_allow_html=True)
    ui.section("Delhi demonstration-zone risk summary", "all 12 zones at the same replay hour · MODEL PREDICTIONS")
    snap = zone_snapshot(tsel); s2 = snap.sort_values("p_rf", ascending=True)
    m1, m2 = st.columns([2, 3])
    fig = go.Figure(go.Bar(x=s2.p_rf * 100, y=s2.zone, orientation="h", marker_color=[COL[l] for l in s2.alert_level], text=[f"{l}" for l in s2.alert_level], textposition="inside", insidetextfont=dict(color="#0b1220")))
    fig.update_layout(height=430, xaxis_title="flood probability (%)", xaxis_range=[0, 100], title="Flood probability by demonstration zone", showlegend=False); m1.plotly_chart(fig, width="stretch")
    with m2: ui.folium_map(snap, height=430)
    ui.disclaimer(ZONE_DISCLAIMER)

# ------------------------------------------------------------------ Rainfall forecast
elif page == "Rainfall Forecast":
    ui.header("Rainfall Forecast", "Next-1-hour rainfall: AI model vs persistence baseline, with the heavy-rainfall warning",
              [("SYNTHETIC EDUCATIONAL DATA", "synth"), ("MODEL PREDICTIONS", "pred"), ("HYBRID BACKTEST (2024)", "sim")])
    st.caption("Backtest on held-out 2024 real Open-Meteo rainfall; inundation labels remain synthetic/derived. " + SYNTH_LABEL)
    rf = M["rain_forecast"]
    def cards(split, label):
        pe, md = rf["persistence"][split], rf[split]
        g = st.columns(2)
        for col, name, d, other, accent in ((g[0], "Persistence baseline", pe, md, "#94a3b8"), (g[1], f"AI forecast model · {rf['model']}", md, pe, "#22d3ee")):
            col.markdown(f'<div class="panel"><div style="font-weight:800;color:{accent};margin-bottom:6px">{name}</div>', unsafe_allow_html=True)
            c = col.columns(2)
            for cc, key in zip(c, ("MAE", "RMSE")):
                better = d[key] < other[key]; tie = abs(d[key] - other[key]) < 1e-12
                ui.kpi(cc, f"{key} (mm/h) · {label}", f"{d[key]:.3f}", "", None)
                cc.markdown(ui.chip("eq" if tie else ("good" if better else "bad"), "TIE" if tie else ("LOWER = BETTER" if better else "HIGHER")), unsafe_allow_html=True)
            col.markdown("</div>", unsafe_allow_html=True)
    tabs = st.tabs(["Test season (2024)", "Validation season (2023)"])
    with tabs[0]: cards("test", "test")
    with tabs[1]: cards("val", "validation")
    pe, md = rf["persistence"]["test"], rf["test"]; pv, mv = rf["persistence"]["val"], rf["val"]
    wins = lambda a, b: "AI model" if a < b else "persistence"
    st.markdown(f'<div class="panel" style="margin-top:10px"><b>Did the AI model beat persistence?</b> Not clearly. '
                f'<b>Test:</b> MAE is lower for <b>{wins(md["MAE"], pe["MAE"])}</b> ({md["MAE"]:.3f} AI vs {pe["MAE"]:.3f} persistence) and RMSE is lower for <b>{wins(md["RMSE"], pe["RMSE"])}</b> ({md["RMSE"]:.3f} vs {pe["RMSE"]:.3f}). '
                f'<b>Validation:</b> MAE lower for <b>{wins(mv["MAE"], pv["MAE"])}</b> ({mv["MAE"]:.3f} vs {pv["MAE"]:.3f}); RMSE lower for <b>{wins(mv["RMSE"], pv["RMSE"])}</b> ({mv["RMSE"]:.3f} vs {pv["RMSE"]:.3f}). '
                f'The result is mixed, so no clear improvement over persistence is claimed.</div>', unsafe_allow_html=True)
    thr_mm = FM["heavy_rain_3h_mm"]
    st.markdown(f"**Heavy-rainfall threshold:** 3-hour accumulated rainfall ≥ **{thr_mm:.1f} mm** (selected on validation data; IMD's heavy-rain class of 64.5–115.5 mm per 24 h is a documented reference).")
    ui.section("Replay controls", "choose a virtual station label and window from the 2024 real-rainfall test series")
    rt = load_csv("data/cleaned/rainfall_features.csv", parse_dates=["timestamp"]); rt = rt[rt.year == 2024]
    c1, c2, c3 = st.columns([1, 1, 2])
    st_sel = c1.selectbox("Virtual station (synthetic)", sorted(rt.station.unique())); wl = c2.selectbox("Window length (hours)", [24, 48, 72, 120], index=2)
    s = rt[rt.station == st_sel].reset_index(drop=True); wet = s[s.rain_sum6h > 20].index
    start = c3.slider("Window start (hour index)", 0, len(s) - wl, int(max(0, wet[0] - 24)) if len(wet) else 0)
    w = s.iloc[start:start + wl].copy(); w["forecast_next1h"] = np.clip(RM["model"].predict(w[RM["features"]]), 0, None); w["t_target"] = w.timestamp + pd.Timedelta(hours=1)
    fig = go.Figure(); fig.add_bar(x=w.t_target, y=w.target_rain_next1h, name="Actual next-hour rain (synthetic)", marker_color="#22d3ee", opacity=.75)
    fig.add_scatter(x=w.t_target, y=w.forecast_next1h, name="AI forecast", line=dict(color="#facc15", width=2.5))
    fig.add_scatter(x=w.t_target, y=w.rain_mm, name="Persistence prediction", line=dict(color="#94a3b8", dash="dot"))
    fig.update_layout(height=380, yaxis_title="mm/h", title="Actual vs predicted next-hour rainfall"); st.plotly_chart(fig, width="stretch")
    fig = go.Figure(); fig.add_scatter(x=w.timestamp, y=w.rain_sum3h, name="3-h accumulated rainfall", fill="tozeroy", line=dict(color="#a78bfa"))
    fig.add_hline(y=thr_mm, line=dict(color="#fb923c", dash="dash"), annotation_text=f"heavy-rain threshold {thr_mm:.1f} mm", annotation_font_color="#fb923c")
    fig.update_layout(height=260, yaxis_title="mm", title="Heavy-rainfall warning: 3-hour accumulation vs threshold"); st.plotly_chart(fig, width="stretch")
    pick = st.select_slider("Inspect an hour", options=list(w.timestamp), value=w.timestamp.iloc[min(30, len(w) - 1)]); rr = w[w.timestamp == pick].iloc[0]; hv = rr.rain_sum3h >= thr_mm
    k = st.columns(5); ui.kpi(k[0], "Station", st_sel, "synthetic"); ui.kpi(k[1], "Rain now / last 3 h", f"{rr.rain_mm:.1f} / {rr.rain_sum3h:.1f} mm", "")
    ui.kpi(k[2], "AI forecast next hour", f"{rr.forecast_next1h:.1f} mm", f"persistence: {rr.rain_mm:.1f} mm"); ui.kpi(k[3], "Actual next hour", f"{rr.target_rain_next1h:.1f} mm", "synthetic")
    ui.kpi(k[4], "Heavy-rainfall warning", YN(hv), f"3 h ≥ {thr_mm:.1f} mm", "#fb923c" if hv else "#22c55e")
    st.markdown("**Recent rainfall history (12 hours up to the selected hour)**")
    st.dataframe(w[w.timestamp <= pick].tail(12)[["timestamp", "rain_mm", "rain_sum3h", "forecast_next1h", "target_rain_next1h"]].rename(columns={"rain_mm": "rain_now_mm", "rain_sum3h": "last_3h_mm", "forecast_next1h": "ai_forecast_next_hour", "target_rain_next1h": "actual_next_hour"}).round({"rain_now_mm": 2, "last_3h_mm": 2, "ai_forecast_next_hour": 2, "actual_next_hour": 2}), hide_index=True, width="stretch")

# ------------------------------------------------------------------ Predictor
elif page == "Flood / Inundation Predictor":
    ui.header("Flood / Inundation Predictor", "Rainfall input → forecast → inundation probability → YES/NO → graded alert")
    st.markdown(tag("USER INPUT", "#238636") + tag("MODEL PREDICTIONS") + tag("SYNTHETIC EDUCATIONAL DATA", "#8957e5"), unsafe_allow_html=True)
    st.caption(ZONE_DISCLAIMER + " Models were trained on synthetic data; outputs are demonstrations, not real warnings.")
    pn = st.selectbox("Example scenario (editable — then click Predict Flood Risk)", list(PU.PRESET_SPECS)); P = PU.preset_inputs(pn)
    zone_names = [z[0] for z in ZONES]
    with st.form("predict_form"):
        zname = st.selectbox("Demonstration zone", zone_names, index=zone_names.index(P["zone"]), key="z" + pn)
        zz = next(z for z in ZONES if z[0] == zname)
        st.caption(f"Zone attributes (SYNTHETIC): elevation {zz[4]} m, drainage {zz[5]} mm/h, impervious {zz[6]}, low-lying {bool(zz[7])}")
        cols = st.columns(7); labels = ["now (t)", "t-1h", "t-2h", "t-3h", "t-4h", "t-5h", "t-6h"]
        h = [cols[i].number_input(f"Rain {labels[i]} (mm)", 0.0, 150.0, float(P["h"][i]), 0.5, key=f"h{i}{pn}") for i in range(7)]
        c2 = st.columns(4)
        s12 = c2[0].number_input("Rain last 12 h (mm)", 0.0, 400.0, float(P["s12"]), 1.0, key="s12" + pn)
        s24 = c2[1].number_input("Rain last 24 h (mm)", 0.0, 600.0, float(P["s24"]), 1.0, key="s24" + pn)
        api = c2[2].number_input("Antecedent wetness index (mm)", 0.0, 400.0, float(P["api"]), 1.0, key="api" + pn)
        hour = c2[3].slider("Hour of day", 0, 23, int(P["hour"]), key="hr" + pn)
        go_btn = st.form_submit_button("Predict Flood Risk", type="primary")
    if go_btn:
        st.session_state["pred"] = dict(h=h, s12=s12, s24=s24, api=api, hour=hour, zone=zname)
    if "pred" in st.session_state:
        q = st.session_state["pred"]; R = PU.predict(FM, RM, q["h"], q["s12"], q["s24"], q["api"], q["hour"], q["zone"])
        lvl, p_rf, fc = R["level"], R["p_rf"], R["fc"]; X = R["X"]; row = R["row"]
        banner(lvl, MSG[lvl])
        k = st.columns(5)
        k[0].metric("Flood probability (RF)", f"{p_rf:.1%}"); k[1].metric("Binary prediction", "FLOOD" if R["binary"] else "NO FLOOD")
        k[2].metric("Risk level", lvl); k[3].metric("Forecast next-hour rain", f"{fc:.1f} mm"); k[4].metric("Heavy-rain warning (3 h ≥ %.1f mm)" % FM["heavy_rain_3h_mm"], YN(R["heavy"]))
        st.write(f"**Warning message:** {MSG[lvl]}")
        st.write(f"Logistic Regression probability: **{R['p_lr']:.1%}** (its threshold {FM['thresholds']['logreg']:.3f}) · Rainfall-threshold baseline: **{'ALARM' if R['heavy'] else 'no alarm'}**")
        contrib = list(PU.contributions(FM, X).iloc[0].items())
        cdf = pd.DataFrame(contrib, columns=["factor", "effect on probability"]).sort_values("effect on probability", ascending=False)
        st.subheader("Main contributing factors")
        st.caption("Occlusion analysis: probability change when a factor is replaced by a neutral value (positive = raises risk). Descriptive, not causal.")
        st.plotly_chart(px.bar(cdf, x="effect on probability", y="factor", orientation="h", template="floodguard").update_layout(yaxis=dict(autorange="reversed"), height=330), width="stretch")
        st.success("Top factors: " + ", ".join(cdf.head(3).factor)); synth_note()

# ------------------------------------------------------------------ Map
elif page == "Inundation Map":
    ui.header("Delhi Inundation Map", "Predicted inundation zones with graded alert — LOW · MODERATE · HIGH · SEVERE",
              [("MODEL PREDICTIONS", "pred"), ("REAL OPEN-METEO RAINFALL", "pred"), ("DERIVED INUNDATION LABELS", "synth")])
    ui.disclaimer(ZONE_DISCLAIMER + "  ·  Click a marker for rainfall, probability, inundation YES/NO, alert level and main factors.")
    if TP is None: st.error("test_predictions.csv missing"); st.stop()
    g = TP.groupby("timestamp").agg(n_alert=("alert_level", lambda s: (s != "LOW").sum()), n_flood=("flood_next1h", "sum"), pmax=("p_rf", "max"))
    ev = g[(g.n_alert > 0) | (g.n_flood > 0)].index
    pick = st.selectbox("Replay hour (2024 held-out monsoon — alert/derived-flood hours)", list(ev), index=int(np.argmax(g.loc[ev].pmax.values)))
    snap = zone_snapshot(pick); top = snap.sort_values("p_rf", ascending=False).iloc[0]
    ui.banner(top.alert_level, MSG[top.alert_level], f"Highest risk: {top.zone} ({top.p_rf*100:.0f} %) · replay hour {pick} (+1 h) · {SYNTH_LABEL}")
    lv = st.columns(4)
    for c_, l_ in zip(lv, ALERT_LEVELS): ui.kpi(c_, f"{l_} zones", int((snap.alert_level == l_).sum()), "of 12 demonstration zones", COL[l_])
    ui.folium_map(snap, height=600)
    snap["inundation_predicted"] = snap.pred_rf.map({1: "YES", 0: "NO"}); snap["simulated_flood"] = snap.flood_next1h.map({1: "Yes", 0: "No"})
    ui.section("Zone table", "MODEL PREDICTIONS on synthetic data")
    st.dataframe(snap[["zone", "rain_fc_next1h", "p_rf", "inundation_predicted", "alert_level", "simulated_flood", "factors"]].rename(columns={"rain_fc_next1h": "predicted_rain_next_1h_mm", "p_rf": "flood_probability", "factors": "main_contributing_factors"}).sort_values("flood_probability", ascending=False).round({"predicted_rain_next_1h_mm": 2, "flood_probability": 3}), hide_index=True, width="stretch")
    st.caption("Main factors = percentage-point drop in Random Forest flood probability when that factor group is set to a neutral value (descriptive; effects overlap, so they need not add up). Base-map tiles need an internet connection. Zone coordinates and attributes belong to the project's demonstration dataset. " + SYNTH_LABEL)
    png = ROOT / "results" / "maps" / "delhi_inundation_map.png"
    with st.expander("Static offline map of the peak test hour (exported by the pipeline)"):
        if png.exists(): st.image(str(png))

# ------------------------------------------------------------------ Performance
elif page == "Model Performance":
    ui.header("Model Performance", "Rainfall-threshold baseline vs Logistic Regression vs Random Forest · real rainfall / derived labels", [("SYNTHETIC EDUCATIONAL DATA", "synth"), ("SIMULATED RESULTS", "sim")]); st.warning(SYNTH_LABEL + " Metrics come from code executed by src/run_pipeline.py using real Open-Meteo rainfall and synthetic/derived inundation labels (results/metrics.json).")
    cmp = load_csv("results/model_comparison.csv")
    st.subheader("Rainfall-threshold baseline vs Logistic Regression vs Random Forest · real rainfall / derived labels (test season, untouched until final)")
    st.dataframe(cmp[["model", "accuracy", "precision", "recall", "f1", "roc_auc", "pr_auc"]].round(4), width="stretch", hide_index=True)
    st.subheader("Confusion matrices (rows = actual, columns = predicted)")
    cols = st.columns(3)
    for c_, r_ in zip(cols, cmp.itertuples()):
        c_.markdown(f"**{r_.model}**"); c_.table(pd.DataFrame([[r_.TN, r_.FP], [r_.FN, r_.TP]], index=["actual NO", "actual FLOOD"], columns=["pred NO", "pred FLOOD"]))
    st.image(str(ROOT / "results/figures/confusion_matrices.png"))
    st.subheader("Event-level objectives: zone IoU and alert lead time")
    st.dataframe(cmp[["model", "pooled_zone_IoU", "mean_hourly_zone_IoU", "n_events", "events_detected", "median_lead_h"]].round(3), width="stretch", hide_index=True)
    st.caption(M["lead_time"]["definition"] + " Lead times are short because simulated flooding reacts to rainfall within the hour.")
    fa = M["fp_fn_analysis"]; st.subheader("False-positive / false-negative analysis (Random Forest, test)")
    k = st.columns(4); [k[i].metric(n, fa["counts"].get(n, 0)) for i, n in enumerate(["TP", "FP", "FN", "TN"])]
    st.write(f"Missed floods (FN): mean 3-h rain {fa['FN_mean_rain_sum3h']:.1f} mm vs {fa['TP_mean_rain_sum3h']:.1f} mm for detected floods; {fa['FN_share_with_zero_current_rain']:.0%} had zero rain in the current hour. "
             f"False alarms (FP): mean 3-h rain {fa['FP_mean_rain_sum3h']:.1f} mm, i.e. heavy-looking rainfall that stayed below the synthetic flood depth.")
    st.dataframe(load_csv("results/fp_fn_outcome_profile.csv"), width="stretch")
    st.subheader("Alert-level calibration (test)"); al = M["alert_levels"]
    st.dataframe(pd.DataFrame({"level": ALERT_LEVELS, "zone-hours": [al["test_distribution"].get(l, 0) for l in ALERT_LEVELS], "observed simulated flood rate": [round(al["test_flood_rate_by_level"].get(l, float("nan")), 4) for l in ALERT_LEVELS]}), width="stretch", hide_index=True)
    st.caption(al["rule"])
    st.subheader("Random Forest feature importance"); st.image(str(ROOT / "results/figures/rf_feature_importance.png"))
    st.subheader("Rainfall forecast (MAE / RMSE)"); rfm = M["rain_forecast"]
    st.dataframe(pd.DataFrame([{"model": "Persistence", "split": sp, "MAE": rfm["persistence"][sp]["MAE"], "RMSE": rfm["persistence"][sp]["RMSE"]} for sp in ("val", "test")] +
                              [{"model": rfm["model"], "split": sp, "MAE": rfm[sp]["MAE"], "RMSE": rfm[sp]["RMSE"]} for sp in ("val", "test")]).round(4), width="stretch", hide_index=True)
    h = M["heavy_rain_threshold"]; st.subheader("Heavy-rainfall threshold")
    st.write(f"**{h['selected_mm_3h']:.2f} mm in 3 h** — {h['rule']}. Selection: {h['selection']}. Reference: {h['documented_reference']}.")

# ------------------------------------------------------------------ Dataset explorer
elif page == "Dataset Explorer":
    ui.header("Dataset Explorer", "Inspect real rainfall, derived flood features and model outputs"); st.markdown(tag("REAL OPEN-METEO RAINFALL"), unsafe_allow_html=True)
    ui.section("Data categories in this project")
    st.dataframe(pd.DataFrame([
        {"Category": "REAL HISTORICAL/REANALYSIS DATA", "Used?": "YES", "What": "Open-Meteo hourly Delhi weather/rainfall, 2021-2025; monsoon months used for modelling"},
        {"Category": "REAL RECORDED FLOOD OBSERVATIONS", "Used?": "CASE STUDY", "What": "NRSC/ISRO flood maps for 12-13 July 2023; not a dense labelled training set"},
        {"Category": "SYNTHETIC / DERIVED LABELS", "Used?": "YES", "What": "Educational inundation labels and invented zone attributes driven by the real rainfall series"},
        {"Category": "DERIVED FEATURES", "Used?": "YES", "What": "Lags, rolling sums, antecedent index, forecast feature (data/cleaned/)"},
        {"Category": "MODEL PREDICTIONS", "Used?": "YES", "What": "Probabilities and alerts on the held-out 2024 monsoon (data/cleaned/test_predictions.csv)"}]), hide_index=True, width="stretch")
    st.caption(SYNTH_WHY)
    opts = {"[REAL] Open-Meteo regional rainfall replicated to virtual station labels": "data/raw/real_rainfall_hourly.csv", "[DERIVED] Zone-hour inundation table": "data/raw/hybrid_flood_zone_hourly.csv",
            "[DERIVED] Flood features (cleaned, with forecast feature)": "data/cleaned/flood_features.csv", "[MODEL PREDICTIONS] Test predictions (hybrid data)": "data/cleaned/test_predictions.csv"}
    ch = st.selectbox("Dataset", list(opts)); df = load_csv(opts[ch])
    if df is None: st.error("File missing"); st.stop()
    st.write(f"{len(df):,} rows × {df.shape[1]} columns")
    if "zone" in df: zs = st.multiselect("Zones", sorted(df.zone.unique())); df = df[df.zone.isin(zs)] if zs else df
    st.dataframe(df.head(2000), width="stretch"); st.subheader("Summary"); st.dataframe(df.describe().T, width="stretch")
    num = df.select_dtypes("number").columns.tolist(); col = st.selectbox("Histogram column", num)
    st.plotly_chart(px.histogram(df.sample(min(20000, len(df)), random_state=42), x=col, template="floodguard", log_y=True), width="stretch")
    for f in ["eda_overview", "eda_correlation"]:
        if (ROOT / f"results/figures/{f}.png").exists(): st.image(str(ROOT / f"results/figures/{f}.png"))

# ------------------------------------------------------------------ Assistant
elif page == "AI Assistant":
    ui.header("AI Assistant", "Deterministic project Q&A over the executed results (not an LLM)")
    st.caption("Rule-based lookup over executed results. Not an LLM. " + SYNTH_LABEL)
    def answer(q):
        q = q.lower(); rfm = M["classifiers"]["random_forest"]["test"]; bl = M["baseline_threshold_alarm"]["test"]; lr = M["classifiers"]["logreg"]["test"]
        if "why synthetic" in q or ("synthetic" in q and "why" in q): return SYNTH_WHY
        if "objective 2" in q or "partial" in q or "recorded" in q: return "Objective 2 is PARTIAL. " + RECORDED_EVENT_LIMIT + " Lead time and zone IoU were computed against simulated events, not recorded events."
        if "leak" in q: return "No future leakage: data sorted chronologically, lag and rolling features are computed per station from current and past values only, the next-hour rainfall is a target never an input, splits are chronological by monsoon season (train 2021-22, validation 2023, test 2024; 2025 retained as a dry-year stress period), the scaler is fitted on training data only and thresholds are chosen on validation."
        if "persistence" in q and ("beat" in q or "why" in q): return f"Persistence (next hour = current hour) has the lower test MAE ({M['rain_forecast']['persistence']['test']['MAE']:.3f} vs {M['rain_forecast']['test']['MAE']:.3f}) because the synthetic rain comes in spells so the current hour is already a strong predictor; the AI model has slightly lower test RMSE ({M['rain_forecast']['test']['RMSE']:.3f} vs {M['rain_forecast']['persistence']['test']['RMSE']:.3f}). The result is mixed and no clear improvement is claimed."
        if "disclaimer" in q or "official" in q or "warning" in q and "replace" in q: return EDU_DISCLAIMER
        if "baseline" in q or "threshold" in q:
            h = M["heavy_rain_threshold"]; return (f"The mandatory baseline alarms when 3-hour rainfall ≥ {h['selected_mm_3h']:.1f} mm (selected on validation F1). Test precision {bl['precision']:.3f}, recall {bl['recall']:.3f}, F1 {bl['f1']:.3f}. {SYNTH_LABEL}")
        if "lead" in q:
            l = M["lead_time"]["random_forest"]; return f"RF detected {l['events_detected']}/{l['n_events']} derived/synthetic events; median lead {l['lead_time_h_median']} h (min {l['lead_time_h_min']}, max {l['lead_time_h_max']}). {M['lead_time']['definition']} {SYNTH_LABEL}"
        if "iou" in q or "zone" in q:
            z = M["zone_iou"]; return f"Zone-level pooled IoU: baseline {z['threshold_baseline']['pooled_IoU']:.3f}, LogReg {z['logreg']['pooled_IoU']:.3f}, RF {z['random_forest']['pooled_IoU']:.3f}. {SYNTH_LABEL}"
        if "important" in q or "feature" in q:
            return "Top RF features: " + ", ".join(f"{d['feature']} ({d['rf_impurity_importance']:.3f})" for d in M["feature_importance_top5"])
        if "forecast" in q or "mae" in q or "rmse" in q or "persistence" in q:
            r = M["rain_forecast"]; return f"Next-hour rain (test): persistence MAE {r['persistence']['test']['MAE']:.3f}, RMSE {r['persistence']['test']['RMSE']:.3f}; {r['model']} MAE {r['test']['MAE']:.3f}, RMSE {r['test']['RMSE']:.3f}. The model does not clearly beat persistence on MAE."
        if "alert" in q or "level" in q or "severe" in q: return "Alert rule: " + M["alert_levels"]["rule"] + f" (t={M['alert_levels']['t']:.3f})."
        if "false" in q or "fp" in q or "fn" in q or "miss" in q: return f"RF test outcomes: {M['fp_fn_analysis']['counts']}. Missed floods (FN) had mean 3h rain {M['fp_fn_analysis']['FN_mean_rain_sum3h']:.1f} mm vs {M['fp_fn_analysis']['TP_mean_rain_sum3h']:.1f} mm for detected ones."
        if "accuracy" in q or "precision" in q or "recall" in q or "random forest" in q or "performance" in q or "metric" in q:
            return f"Test: RF precision {rfm['precision']:.3f}, recall {rfm['recall']:.3f}, F1 {rfm['f1']:.3f}, ROC-AUC {rfm['roc_auc']:.3f}; LogReg F1 {lr['f1']:.3f}; baseline F1 {bl['f1']:.3f}. {SYNTH_LABEL}"
        if "data" in q or "real" in q or "synthetic" in q or "kaggle" in q: return f"Rainfall/weather is REAL Open-Meteo historical/reanalysis data for 2021-2025. Inundation labels and zone attributes are synthetic/derived for education. NRSC/ISRO 12-13 July 2023 flood maps are included as real recorded-event case-study evidence."
        if "objective" in q: return "See About / Methodology for the official objectives."
        return "I can answer about: baseline, forecast MAE/RMSE, model metrics, lead time, zone IoU, alert levels, feature importance, false positives/negatives, data honesty."
    if "chat" not in st.session_state: st.session_state.chat = []
    for r, t in st.session_state.chat: st.chat_message(r).write(t)
    if q := st.chat_input("Ask about the project results..."):
        try: a = answer(q)
        except Exception as e: a = f"Sorry, could not answer ({e})."
        st.session_state.chat += [("user", q), ("assistant", a)]; st.chat_message("user").write(q); st.chat_message("assistant").write(a)

# ------------------------------------------------------------------ About
else:
    ui.header("About / Methodology", "Objectives, data honesty, zone terminology and method")
    st.markdown(f"""**Course:** CSE276 – Artificial Intelligence · Lovely Professional University · Section K3P25OR · Group G1  
**Members:** Aditi — 12510057 — RK3P25ORB64 · Deepika — 12519640 — RK3P25ORB32  
**Source:** Smart India Hackathon 2026 · Problem Statement SIH26071 · Ministry of Earth Sciences (MoES)

### Official problem statement
"{PROBLEM_STATEMENT}"

### Official objectives
1. Build a warning system that forecasts heavy rainfall and converts it into a predicted inundation map with a graded alert.
2. Produce a rainfall-to-inundation model with alert lead time and zone-level accuracy against recorded events.
3. Report alert precision/recall on flood events, lead time, zone-level IoU.

**Mandatory baseline:** Rainfall-threshold alarm. **Mandatory deliverable:** City map with predicted inundation zones and alert banner.

### Data honesty
| Label | Meaning here |
|---|---|
| REAL HISTORICAL/REANALYSIS DATA | Open-Meteo hourly Delhi rainfall/weather (2021-2025); monsoon months used for modelling |
| REAL RECORDED FLOOD OBSERVATIONS | NRSC/ISRO maps for 12 and 13 July 2023, used as case-study evidence |
| SYNTHETIC / DERIVED DATA | Inundation labels + 12 demonstration-zone attributes; rainfall driver itself is real Open-Meteo data |
| SIMULATED RESULTS | Metrics from running the code on synthetic data |
| MODEL PREDICTIONS | Outputs of the trained models |
| USER INPUT | Values typed on the predictor page |

**{SYNTH_LABEL}** {RECORDED_EVENT_LIMIT}

**Zones.** {ZONE_DISCLAIMER} The 12 zones carry the names of Delhi localities (e.g. Najafgarh, ITO) only as labels; they are not official zones, wards or districts, and nothing here claims they are verified flood hotspots. The inundation label is generated by an educational rule from real rainfall plus invented drainage/terrain attributes; models learn that rule, so classifier scores do **not** show real Delhi flood-prediction accuracy. The two NRSC maps provide real-event case-study evidence only.

### Method
Chronological monsoon split: train 2021–2022, validation 2023, test 2024. The 2025 monsoon is retained as a dry-year stress period rather than used for threshold/model selection. Lag/rolling features per station using past values only; the next-hour target is never an input. Scalers fit on train only. Thresholds selected on validation; test used once for final reporting.
Pipeline: persistence baseline → HistGradientBoosting next-hour forecast (out-of-fold forecast feature for train years) → rainfall-threshold alarm → Logistic Regression and Random Forest classifiers → alert grading → zone IoU and lead time.

Kaggle dataset: {KAGGLE_URL}""")

st.markdown("---")
st.caption("⚠ " + EDU_DISCLAIMER + "  ·  " + SYNTH_LABEL + "  ·  " + ZONE_DISCLAIMER)
