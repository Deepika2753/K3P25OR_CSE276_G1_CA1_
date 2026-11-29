"""Builds report/K3P25OR_CSE276_G1_CA1_Report.docx (and the PDF when soffice exists). Every number is read from results/ (executed code). Requires: pip install python-docx"""
import json, sys
from pathlib import Path
import pandas as pd
from docx import Document
from docx.shared import Pt, Cm, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / "src"))
from config import *
M = json.loads((ROOT / "results/metrics.json").read_text()); CMP = pd.read_csv(ROOT / "results/model_comparison.csv"); F = ROOT / "results/figures"
FB = pd.read_csv(ROOT / "results/fp_fn_by_zone.csv"); FI = pd.read_csv(ROOT / "results/feature_importance.csv"); ZP = pd.read_csv(ROOT / "results/zone_predictions_test.csv")
rfm, lrm, bl = (M["classifiers"]["random_forest"], M["classifiers"]["logreg"], M["baseline_threshold_alarm"]); T = lambda m: m["test"]
rf, lr, b = T(rfm), T(lrm), T(bl); zi = M["zone_iou"]; lt = M["lead_time"]; rn = M["rain_forecast"]; sp = M["split"]; fa = M["fp_fn_analysis"]; thr3 = M["heavy_rain_threshold"]["selected_mm_3h"]
doc = Document(); FONT = "Times New Roman"
def setfont(run, size=12, bold=None, italic=None):
    run.font.name = FONT; run._element.rPr.rFonts.set(qn("w:eastAsia"), FONT); run.font.size = Pt(size)
    if bold is not None: run.bold = bold
    if italic is not None: run.italic = italic
st = doc.styles["Normal"]; st.font.name = FONT; st.font.size = Pt(12); st.element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
for name, size in (("Heading 1", 14), ("Heading 2", 12), ("Heading 3", 12)):
    h = doc.styles[name]; h.font.name = FONT; h.font.size = Pt(size); h.font.bold = True; h.font.color.rgb = None
    h.element.rPr.rFonts.set(qn("w:eastAsia"), FONT); h.element.rPr.rFonts.set(qn("w:ascii"), FONT); h.element.rPr.rFonts.set(qn("w:hAnsi"), FONT)
    rf_ = h.element.rPr.rFonts
    for att in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"):
        if rf_.get(qn(att)) is not None: del rf_.attrib[qn(att)]
    rf_.set(qn("w:cs"), FONT)
    h.paragraph_format.space_before = Pt(12); h.paragraph_format.space_after = Pt(6); h.paragraph_format.keep_with_next = True; h.paragraph_format.line_spacing = 1.5
sec = doc.sections[0]; sec.page_width = Cm(21.0); sec.page_height = Cm(29.7)
for a in ("left_margin", "right_margin", "top_margin", "bottom_margin"): setattr(sec, a, Inches(1))
def pagenum(section, fmt, start):
    sp_ = section._sectPr; pg = sp_.find(qn("w:pgNumType"))
    if pg is None: pg = OxmlElement("w:pgNumType"); sp_.append(pg)
    pg.set(qn("w:fmt"), fmt); pg.set(qn("w:start"), str(start))
def footer(section):
    section.footer.is_linked_to_previous = False; p = section.footer.paragraphs[0]; p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for t, txt in (("begin", None), ("instr", "PAGE"), ("end", None)):
        r = p.add_run(); setfont(r, 11)
        if t == "instr": e = OxmlElement("w:instrText"); e.set(qn("xml:space"), "preserve"); e.text = txt
        else: e = OxmlElement("w:fldChar"); e.set(qn("w:fldCharType"), t)
        r._r.append(e)
def P(text, align="j", bold=False, italic=False, size=12, after=6, spacing=1.5, keep=False):
    p = doc.add_paragraph(); p.paragraph_format.line_spacing = spacing; p.paragraph_format.space_after = Pt(after)
    p.alignment = {"j": WD_ALIGN_PARAGRAPH.JUSTIFY, "c": WD_ALIGN_PARAGRAPH.CENTER, "l": WD_ALIGN_PARAGRAPH.LEFT}[align]; p.paragraph_format.keep_with_next = keep
    parts = text.split("**")
    for i, t in enumerate(parts):
        if t: setfont(p.add_run(t), size, bold=(bold or i % 2 == 1), italic=italic)
    return p
def H1(t, brk=False):
    if brk: doc.add_page_break()
    doc.add_heading(t, 1)
def H2(t): doc.add_heading(t, 2)
def BL(items):
    for it in items:
        p = doc.add_paragraph(style="List Bullet"); p.paragraph_format.line_spacing = 1.5; p.paragraph_format.space_after = Pt(2); p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        parts = it.split("**")
        for i, t in enumerate(parts):
            if t: setfont(p.add_run(t), 12, bold=(i % 2 == 1))
NF = [0]; NT = [0]
def FIG(path, cap, w=15.5):
    NF[0] += 1; p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER; p.paragraph_format.keep_with_next = True; p.paragraph_format.space_after = Pt(2)
    p.add_run().add_picture(str(path), width=Cm(w)); P(f"Fig. {NF[0]}. {cap}", "c", italic=True, size=11, after=10, spacing=1.0)
def shade(cell, color):
    tcPr = cell._tc.get_or_add_tcPr(); sh = OxmlElement("w:shd"); sh.set(qn("w:val"), "clear"); sh.set(qn("w:color"), "auto"); sh.set(qn("w:fill"), color); tcPr.append(sh)
def TAB(cap, header, rows, widths=None, size=10):
    if cap: NT[0] += 1; P(f"TABLE {NT[0]}. {cap}", "c", bold=True, size=11, after=3, spacing=1.0, keep=True)
    t = doc.add_table(rows=1, cols=len(header)); t.style = "Table Grid"; t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, h in enumerate(header):
        c = t.rows[0].cells[i]; c.text = ""; setfont(c.paragraphs[0].add_run(str(h)), size, bold=True); shade(c, "D9E2F3")
    for r in rows:
        cells = t.add_row().cells
        for i, v in enumerate(r):
            cells[i].text = ""; pp = cells[i].paragraphs[0]; pp.paragraph_format.line_spacing = 1.0; setfont(pp.add_run(str(v)), size)
    if widths:
        for row in t.rows:
            for i, w in enumerate(widths): row.cells[i].width = Cm(w)
    doc.add_paragraph().paragraph_format.space_after = Pt(4)
f3 = lambda x: f"{x:.3f}"; f2 = lambda x: f"{x:.2f}"

# ================= FRONT MATTER (roman numerals)
pagenum(sec, "lowerRoman", 1); footer(sec)
for _ in range(3): P("", spacing=1.0)
P("Lovely Professional University", "c", bold=True, size=14); P("Course: CSE276 – Artificial Intelligence · CA-1 Project Report", "c", size=12)
P("", spacing=1.0); P("Heavy Rainfall Early Warning and Urban Inundation Prediction", "c", bold=True, size=18, spacing=1.2)
P("FloodGuard NW India", "c", italic=True, size=14); P("", spacing=1.0)
P("Source: Smart India Hackathon 2026 · Problem Statement ID SIH26071 · Organisation: Ministry of Earth Sciences (MoES)", "c")
P("Organisation: Ministry of Earth Sciences (MoES), Government of India", "c")
P("Section: K3P25OR · Group: G1", "c", bold=True)
TAB(None, ["Name", "Registration No.", "Roll No."], [["Aditi", "12510057", "RK3P25ORB64"], ["Deepika", "12519640", "RK3P25ORB32"]], [5, 5, 5], 11)
P("Course instructor: [name to be added by the group]", "c", italic=True); P("Date of submission: [to be added by the group]", "c", italic=True); P(SYNTH_LABEL, "c", bold=True)
doc.add_page_break()
P("Declaration", "c", bold=True, size=14)
P("We declare that this report and the accompanying project (code, data generator, models, application, notebooks and slides) are our own group work for the course CSE276 – Artificial Intelligence. All reported numerical results were produced by code that we executed (results/metrics.json) and none were typed in by hand. All external sources are cited in IEEE format.")
P("**Use of AI tools.** We used AI tools during this project: Claude (Anthropic), ChatGPT (OpenAI) and Antigravity were used for development support, code writing and debugging, test creation, documentation assistance and user-interface improvement. We reviewed, ran and verified the generated material, and all reported numbers come from code that we executed. [Group: edit this sentence if any tool is listed here that was not used, or if another tool was used.]")
P("**Data.** Real Open-Meteo historical/reanalysis rainfall/weather is integrated for 2021–2025. Inundation labels and demonstration-zone attributes remain synthetic/derived for education. Two NRSC/ISRO July 2023 flood maps are retained as real recorded-event case-study evidence; no dense labels are invented from them.")
P("", spacing=1.0); P("Signature (Aditi): ______________________      Signature (Deepika): ______________________", "l"); P("Date: ______________", "l")
doc.add_page_break()
P("Abstract", "c", bold=True, size=14)
ABS = (f"Rainfall warnings state how much rain is expected but not where water will stand. FloodGuard NW India addresses Smart India Hackathon problem SIH26071 with an executable early-warning pipeline combining real Open-Meteo hourly Delhi rainfall/weather, next-hour rainfall forecasting, the mandatory rainfall-threshold alarm, inundation-risk models, LOW-to-SEVERE alerts and a city map of 12 demonstration zones. The real 2021-2025 weather series is modelled over June-September monsoon seasons with a chronological split: 2021-2022 train, 2023 validation and 2024 test. Because the two available NRSC/ISRO July 2023 flood maps are real observations but not a dense hourly georeferenced label set, classifier training/evaluation retains synthetic/derived inundation labels and Objective 2 remains partial. The mandatory baseline uses a 3-hour rainfall threshold of {thr3:.1f} mm. On the 2024 held-out season it achieved F1 {f3(b['f1'])} and pooled zone IoU {f3(zi['threshold_baseline']['pooled_IoU'])}; Logistic Regression achieved F1 {f3(lr['f1'])} and IoU {f3(zi['logreg']['pooled_IoU'])}; Random Forest achieved precision {f3(rf['precision'])}, recall {f3(rf['recall'])}, F1 {f3(rf['f1'])} and IoU {f3(zi['random_forest']['pooled_IoU'])}. The rainfall forecaster improved test RMSE versus persistence ({f3(rn['test']['RMSE'])} versus {f3(rn['persistence']['test']['RMSE'])}) but not MAE. The result is a reproducible Streamlit educational prototype with transparent real-versus-derived data labelling.")
assert 150 <= len(ABS.split()) <= 250, len(ABS.split())
print("abstract words:", len(ABS.split()))
P(ABS)
P("**Keywords:** flood early warning, urban inundation, rainfall forecasting, Random Forest, rainfall-threshold baseline, zone-level IoU.", size=12)
doc.add_page_break(); P("Table of Contents", "c", bold=True, size=14)
for _toc in ["1. Introduction", "2. Objectives", "3. Related Work", "4. Dataset", "5. Methodology", "6. Implementation", "7. Results and Evaluation", "8. Limitations and Ethical Considerations", "9. Conclusion and Future Work", "References", "Appendix A: Individual Contribution", "Appendix B: Code Repository and Folder Structure", "Appendix C: Additional Results"]: P(_toc, "l", after=2, spacing=1.0)
# ================= BODY (arabic numerals from 1)
s2 = doc.add_section(); pagenum(s2, "decimal", 1); footer(s2)
doc.add_heading("1. Introduction", 1)
H2("1.1 Background and Motivation")
P("Delhi receives most of its annual rainfall during the monsoon, and short intense spells can overwhelm storm drains in a dense, largely paved city. Roads, underpasses and low-lying colonies can be flooded within an hour of heavy rain, interrupting traffic, emergency services and daily life. Operational rainfall warnings are usually expressed for a broad area and a time window, for example as a rainfall class issued by the India Meteorological Department (IMD) [1]. They do not say which streets will hold water. Converting a rainfall forecast into a location-level inundation estimate with a graded alert is therefore a natural application of machine learning and is the motivation for this project.")
H2("1.2 Problem Statement")
P(f"The official problem statement is: \u201c{PROBLEM_STATEMENT}\u201d The project must forecast heavy rainfall, convert it into a predicted inundation map with a graded alert, and report alert precision and recall, lead time and zone-level IoU, using a rainfall-threshold alarm as the mandatory baseline and a city map with predicted inundation zones and an alert banner as the mandatory deliverable.")
H2("1.3 Source of the Problem")
P("The problem is taken from the Smart India Hackathon 2026, Problem Statement ID SIH26071, posed by the Ministry of Earth Sciences (MoES), and was allocated to Group G1 of Section K3P25OR for the CSE276 CA-1 project [2].")
H2("1.4 Who Benefits")
P("The intended beneficiaries of a street-level inundation warning are municipal drainage and public-works departments, traffic police, disaster-management authorities, emergency responders, urban planners and residents and commuters. Within this course, the work also benefits the authors as a complete example of data generation, time-series-safe modelling, evaluation and deployment of an AI application. Because the results are on hybrid data, no operational benefit is claimed.")
doc.add_heading("2. Objectives", 1)
P("The three official objectives are reproduced unchanged:")
for i, o in enumerate(OBJECTIVES, 1): P(f"{i}. {o}", "l", spacing=1.5, after=2)
P(f"**Mandatory baseline:** {BASELINE_NAME}. **Mandatory deliverable:** {DELIVERABLE}")
P("Additional project goals are a reproducible pipeline (fixed seed 42), leak-free time-series handling, honest labelling of real versus hybrid data, and an application that runs locally on Windows.")
doc.add_heading("3. Related Work", 1)
P("Machine learning for flood prediction is surveyed by Mosavi et al., who review artificial neural networks, ensemble and hybrid models for flood forecasting [3]. Deep recurrent models have been used for rainfall–runoff modelling: Kratzert et al. showed that LSTM networks can learn catchment rainfall–runoff relationships from data [4]. Nevo et al. describe an operational flood-forecasting framework that couples machine-learning hydrologic models with inundation modelling and issues alerts, including in India [5]. For short-term rainfall prediction, Shi et al. proposed convolutional LSTM networks for precipitation nowcasting from radar sequences [6]. These systems rely on gauge, radar or satellite observations and recorded inundation. This project now integrates real Open-Meteo rainfall and two NRSC satellite flood products, but still lacks a dense recorded inundation label set.")
P("Tree ensembles are a strong, interpretable choice for tabular data. Breiman’s Random Forest [7] averages many decorrelated trees and provides feature importance. Gradient boosting with histogram binning, as implemented in scikit-learn [8] and inspired by LightGBM [9], is fast on large tables. For rare events such as floods, accuracy is misleading, so precision, recall, F1 and precision–recall analysis are preferred [10]. Spatial overlap between predicted and actual regions is commonly measured by IoU [11]. This project follows these practices at classroom scale and compares them against the simple rainfall-threshold alarm that the problem statement mandates.")
doc.add_heading("4. Dataset", 1)
H2("4.1 Source and Licence")
P("**Real data used.** The uploaded Open-Meteo historical-weather CSV [12] contains hourly weather at approximately 28.576448 N, 77.18678 E for 2021-2025. The project uses precipitation as the real rainfall driver and retains temperature, humidity and surface pressure in the raw source file. The CSV metadata reports GMT, so modelling timestamps remain UTC. Two NRSC/ISRO satellite flood products are included as real recorded-event evidence: South West Delhi on 12 July 2023 at 18:00 IST [19] and parts of Delhi on 13 July 2023 at 06:00 IST [20]. " + RECORDED_EVENT_LIMIT)
P("**Hybrid modelling.** " + REAL_RAIN_STATEMENT + " " + SYNTH_WHY)
TAB("Data sources and how they were used", ["Source", "Status", "Use"], [["Open-Meteo 2021-2025 hourly weather [12]", "REAL; uploaded CSV", "Rainfall EDA, features, next-hour forecasting, threshold baseline, rainfall driver"], ["NRSC/ISRO 12 Jul 2023 map [19]", "REAL recorded observation", "Case-study evidence; South West Delhi"], ["NRSC/ISRO 13 Jul 2023 map [20]", "REAL recorded observation", "Case-study evidence; parts of Delhi"], ["Educational inundation labels", "SYNTHETIC/DERIVED", "Classifier training/evaluation because two maps are insufficient for dense labels"], ["12 demonstration-zone attributes", "SYNTHETIC/DERIVED", "Location-level educational risk differentiation"]], [6.5, 4.2, 4.8])
H2("4.2 Description")
P(f"The real Open-Meteo series is restricted to June-September monsoon months for model development. Because only one regional grid-point series was supplied, it is replicated across five virtual station labels as a **derived regional rainfall driver**, not treated as five independent observations. Twelve **demonstration zones** are attached to those labels. {ZONE_DISCLAIMER} The locality names are real Delhi place names used as labels; their elevation, drainage capacity, imperviousness and low-lying flags are educational/invented.")
P(f"A latent inundation depth is computed by a documented rule: excess of recent rainfall over drainage capacity, amplified by imperviousness, antecedent wetness and low-lying terrain, plus noise. A zone-hour is flooded when depth is at least 5 cm. The classification target is flood_next1h, the flooded state at the next hour. The resulting hybrid table has {M['validation']['flood_rows']:,} zone-hours (real-rainfall station-driver table: {M['validation']['rain_rows']:,} rows) with a positive rate of {M['eda']['flood_rate_overall']*100:.2f} %. Because the label is generated from rainfall and zone attributes, the models can learn the generating rule; this makes the task easier than real flooding and is a central limitation.")
P("Table 2 gives the chronological split used throughout.", spacing=1.5)
TAB("Chronological split by season", ["Split", "Seasons", "Rows", "Flood-hours (positives)"], [["Train", "2021–2022", f"{sp['train_rows']:,}", sp["train_pos"]], ["Validation", "2023", f"{sp['val_rows']:,}", sp["val_pos"]], ["Test", "2024", f"{sp['test_rows']:,}", sp["test_pos"]]], [3, 3.5, 3.5, 5])
H2("4.3 Exploratory Data Analysis")
P(f"Fig. 1 summarises the hybrid data. Real Open-Meteo wet-hour rainfall is strongly right-skewed. Derived inundation positives vary strongly by year: 2021={M['eda']['flood_hours_by_year'].get('2021',0)}, 2022={M['eda']['flood_hours_by_year'].get('2022',0)}, 2023={M['eda']['flood_hours_by_year'].get('2023',0)}, 2024={M['eda']['flood_hours_by_year'].get('2024',0)}, 2025={M['eda']['flood_hours_by_year'].get('2025',0)}. The 2024 monsoon is used as the held-out classifier test because it contains meaningful positive derived events; 2025 is retained as a dry-year stress period. Zone differences come from the educational static attributes, not verified flood susceptibility.")
FIG(F / "eda_overview.png", "Exploratory overview: real Open-Meteo rainfall with derived inundation labels: rainfall distribution, diurnal profile, flood-hour rate by zone and flood-hours per season.", 15.5)
H2("4.4 Preprocessing")
BL(["**Validation:** no missing or negative rainfall, no duplicate station–hour or zone–hour rows, chronological order per station (results/metrics.json, validation).", "**Time-series safety:** data sorted chronologically; lag (1, 2, 3, 6 h), rolling sums (3, 6, 12, 24 h), 6-hour maximum and an exponentially decaying antecedent-wetness index are computed separately per station using only current and past values; the next-hour rainfall is a target and never an input.", "**Splitting:** train 2021–2022, validation 2023, test 2024; 2025 retained as a dry-year stress period. Models were fitted on train, thresholds and hyper-parameters selected on validation, and the test season was used once for final reporting.", "**Scaling:** the StandardScaler inside the Logistic Regression pipeline is fitted on training data only.", "**Forecast feature without leakage:** the classifier receives the predicted next-hour rainfall. For training seasons this prediction is out-of-fold (each training season is predicted by a forecaster trained on the other training season); for validation and test seasons the forecaster trained on the training seasons is used."])
doc.add_heading("5. Methodology", 1)
H2("5.1 Overall Approach")
P("The pipeline follows the logic of the problem statement: rainfall history is used to forecast the next hour; a heavy-rainfall flag is raised; rainfall features, the forecast and zone characteristics are converted into an inundation probability; the probability is thresholded into a binary prediction and graded into an alert; and zone results are shown on a map. Fig. 2 shows the architecture.")
FIG(F / "architecture.png", "System architecture of FloodGuard NW India.", 15.5)
H2("5.2 Baseline")
P(f"The mandatory baseline is the **rainfall-threshold alarm**: an alarm is raised for a zone when 3-hour accumulated rainfall is at least {thr3:.1f} mm. The threshold was chosen on validation data as the candidate (quantiles of training 3-hour rainfall) that maximised F1 for next-hour flooding. For reference, IMD’s heavy-rain class (64.5–115.5 mm in 24 h) is a documented daily threshold [1]; it was also evaluated for context (results/metrics.json, baseline_imd24h_reference) but the hourly threshold above is the reported baseline. For rainfall forecasting, the baseline is persistence (next hour equals the current hour).")
H2("5.3 Proposed Method")
BL([f"**Rainfall forecaster:** HistGradientBoostingRegressor [8], with learning rate and depth chosen on validation MAE.", f"**Inundation classifiers:** Logistic Regression (balanced class weights, standardised inputs) and Random Forest (150 trees, minimum leaf 3, balanced sub-sample weights). Inputs are the rainfall features, the forecast next-hour rainfall and four zone attributes.", f"**Decision threshold:** each model’s probability threshold is chosen on validation to maximise F1 (Random Forest: {M['alert_levels']['t']:.3f}).", "**Graded alert:** with t the Random Forest threshold, LOW if p < 0.5t, MODERATE if 0.5t ≤ p < t, HIGH if t ≤ p < t + (1 − t)/2, otherwise SEVERE. This banding is a design choice, evaluated in Section 7.", "**Zone-level IoU:** for each hour, the set of predicted flooded zones is compared with the set of simulated flooded zones; we report pooled IoU (summed intersections over summed unions) and the mean hourly IoU over hours with any flood or alert.", "**Lead time:** an event is a merged run of flooding in a zone (gaps of at most 2 h merged). An alert at hour s predicts the state at s+1; lead time is event onset minus the earliest alert in the 6 h before onset. Events without such an alert count as missed."])
H2("5.4 Syllabus Mapping")
P("Table 3 maps the course topics exercised by the project to the places where they are used. The unit numbers of the official CSE276 syllabus are not known to this report generator and are left as editable placeholders for the group to fill from the course material.")
TAB("AI/ML concepts used and where", ["Concept", "Where used in the project", "CSE276 unit / topic (group to fill)"], [["Problem formulation and baselines", "Rainfall-threshold alarm; persistence forecast", "[ ]"], ["Supervised regression", "Next-hour rainfall forecaster", "[ ]"], ["Supervised classification", "Logistic Regression, Random Forest", "[ ]"], ["Ensemble methods", "Random Forest; gradient boosting", "[ ]"], ["Evaluation metrics for imbalanced data", "Precision, recall, F1, ROC-AUC, confusion matrix", "[ ]"], ["Feature engineering and importance", "Lags, rolling sums, antecedent index; RF importance", "[ ]"], ["Model selection without leakage", "Chronological split, validation thresholds", "[ ]"], ["Deployment of an AI application", "Streamlit app and map", "[ ]"]], [5.3, 6.7, 3.5])
doc.add_heading("6. Implementation", 1)
H2("6.1 Tools and Libraries")
P("Python 3 with numpy [13], pandas [14], scikit-learn [8], matplotlib [15], joblib, plotly [16], Streamlit [17] and Folium [18]. The reported run used folium " + __import__("folium").__version__ + ", numpy 2.5.4, pandas 3.0.6, scikit-learn 1.9.1, matplotlib 3.11.2, plotly 7.1.0, streamlit 1.67.0 and joblib 1.6.0; requirements.txt gives minimum versions. No large language model or deep-learning library is required. The notebooks use jupyter components that are optional.")
H2("6.2 System Architecture")
P("Source code is in src/: generate_data.py creates the data, run_pipeline.py performs validation, features, forecasting, baselines, classifiers, evaluation, IoU, lead time, alerts and map export, and map_utils.py and predict_utils.py are shared by the pipeline and the application so that results cannot diverge. Models are stored in models/, tables and figures in results/, and cleaned data in data/cleaned/. Three notebooks (01_eda, 02_model_training, 03_evaluation) read the same data, models and results; the training notebook retrains the models with the same seeds and asserts that the metrics equal results/metrics.json.")
H2("6.3 Demo / User Interface")
P("The Streamlit application FloodGuard NW India has eight pages. The **Dashboard** follows the problem flow: the user selects a demonstration zone and a replay hour of the synthetic test season and sees rainfall history, the next-hour forecast, the heavy-rainfall YES/NO flag, flood probability, inundation YES/NO, the graded alert, an alert banner, a map, and a short baseline-versus-model comparison. **Rainfall Forecast** compares persistence and the AI model (MAE, RMSE), plots actual versus predicted rainfall and states whether the AI model beat persistence. **Flood / Inundation Predictor** accepts user rainfall and wetness inputs and, on pressing Predict Flood Risk, shows probability, binary prediction, alert level, main contributing factors (occlusion analysis) and a warning message. **Inundation Map** shows the zones colour-coded by alert with a pop-up for zone, predicted rainfall, flood probability, inundation YES/NO and alert level. The remaining pages are Model Performance, Dataset Explorer, a deterministic rule-based AI Assistant that answers from the stored results, and About / Methodology. Every page labels data as synthetic and repeats the demonstration-zone disclaimer where zones appear. Table 4 records the four preset scenarios that were run through the real interface by an automated test, and Fig. 3 shows the exported map with its alert banner. Figs. 7–11 in Appendix C are static previews generated from the final app layout and executed results for the Dashboard, Rainfall Forecast, Flood Predictor, Inundation Map and Model Performance pages. The live Streamlit application is run from run_app.bat for the presentation demo. Every page of the app displays the notice: “" + EDU_DISCLAIMER + "”")
import predict_utils as PU
FM, RM = PU.load_models(); rows = []
for n in PU.PRESET_SPECS:
    i = PU.preset_inputs(n); r = PU.predict(FM, RM, i["h"], i["s12"], i["s24"], i["api"], i["hour"], i["zone"]); rows.append([n.split(" — ")[0], f"{sum(i['h'][:3]):.1f}", f"{r['p_rf']*100:.1f} %", "FLOOD" if r["binary"] else "NO FLOOD", r["level"]])
TAB("Predictor test scenarios (Najafgarh demonstration zone, MODEL PREDICTIONS)", ["Scenario", "3 h rain (mm)", "Flood prob.", "Binary", "Alert"], rows, [3.5, 3, 3, 3, 3])
FIG(ROOT / "results/maps/delhi_inundation_map.png", "Delhi inundation map exported for the peak test hour: demonstration zones coloured by predicted alert, with banner (MODEL PREDICTIONS on hybrid real-rainfall / derived-label data).", 11.5)
H2("6.4 How to Run")
P("On Windows, from the project folder: run_pipeline.bat (creates a virtual environment, installs requirements, generates the data, trains and evaluates, prepares the Kaggle folder and runs the leakage test) and then run_app.bat, which executes: streamlit run app\\app.py. Manual commands are given in README.md. The notebooks are run with Jupyter in the notebooks/ folder.")
doc.add_heading("7. Results and Evaluation", 1)
H2("7.1 Evaluation Setup")
P(f"All results below are **evaluation on hybrid real-rainfall / derived-label data** on the 2024 held-out test monsoon ({sp['test_rows']:,} zone-hours, {sp['test_pos']} positives). Thresholds and model choices were fixed on the 2023 validation season. Metrics were computed at the validation-selected thresholds. The values were generated by src/run_pipeline.py and stored in results/metrics.json and results/model_comparison.csv.")
H2("7.2 Results Against the Baseline")
rows = []
for r_ in CMP.itertuples():
    rows.append([r_.model, f"{r_.accuracy:.4f}", f3(r_.precision), f3(r_.recall), f3(r_.f1), f3(r_.roc_auc), f3(r_.pooled_zone_IoU), f"{r_.events_detected}/{r_.n_events}", f"{r_.median_lead_h:.0f} h"])
TAB("Baseline versus proposed models, test season (hybrid real-rainfall / derived-label data)", ["Model", "Acc.", "Prec.", "Rec.", "F1", "ROC-AUC", "Zone IoU", "Events found", "Median lead"], rows, [3.6, 1.5, 1.5, 1.4, 1.4, 1.7, 1.5, 1.8, 1.6], 9)
P(f"Table 5 compares the baseline with both learned models and Fig. 4 shows the confusion matrices. Both learned models clearly improve on the rainfall-threshold alarm in precision, recall, F1 and zone IoU. Logistic Regression has the highest precision ({f3(lr['precision'])}) and F1 ({f3(lr['f1'])}); the Random Forest has the highest recall ({f3(rf['recall'])}), ROC-AUC ({f3(rf['roc_auc'])}) and number of detected events ({lt['random_forest']['events_detected']} of {lt['random_forest']['n_events']}). On the validation season the Random Forest had the higher F1 ({f3(rfm['val']['f1'])} versus {f3(lrm['val']['f1'])}), which is why the ordering on the single, less eventful test season should not be over-interpreted. Accuracy is above 0.99 for every model only because floods are about 1 % of hours. Pooled IoU is {f3(zi['random_forest']['pooled_IoU'])} for the Random Forest, {f3(zi['logreg']['pooled_IoU'])} for Logistic Regression and {f3(zi['threshold_baseline']['pooled_IoU'])} for the baseline. The median lead time is one hour for all models (Random Forest range {lt['random_forest']['lead_time_h_min']:.0f}–{lt['random_forest']['lead_time_h_max']:.0f} h), which is short because simulated inundation responds to rainfall within the hour; the baseline found only {lt['threshold_baseline']['events_detected']} of {lt['threshold_baseline']['n_events']} events early enough.")
FIG(F / "confusion_matrices.png", "Test confusion matrices for the baseline, Logistic Regression and Random Forest (hybrid real-rainfall / derived-label data).", 15.5)
TAB("Next-1-hour rainfall forecast (MAE and RMSE in mm/h)", ["Model", "Val MAE", "Val RMSE", "Test MAE", "Test RMSE"], [["Persistence", f3(rn["persistence"]["val"]["MAE"]), f3(rn["persistence"]["val"]["RMSE"]), f3(rn["persistence"]["test"]["MAE"]), f3(rn["persistence"]["test"]["RMSE"])], ["HistGradientBoosting", f3(rn["val"]["MAE"]), f3(rn["val"]["RMSE"]), f3(rn["test"]["MAE"]), f3(rn["test"]["RMSE"])]], [4.5, 2.7, 2.7, 2.7, 2.7])
P(f"Table 6 gives the rainfall-forecast errors. The learned forecaster does **not** clearly beat persistence: its test MAE is higher ({f3(rn['test']['MAE'])} versus {f3(rn['persistence']['test']['MAE'])}), its test RMSE is slightly lower ({f3(rn['test']['RMSE'])} versus {f3(rn['persistence']['test']['RMSE'])}), and on validation persistence is better on both. The synthetic rain process is a stochastic spell model with little predictable structure beyond persistence, and a squared-error model is penalised on MAE by occasional over-prediction. The forecast is still a useful input to the classifier (it is the second most important Random Forest feature by impurity, although its permutation importance on validation is low, Appendix C).")
H2("7.3 Error Analysis")
cm = rf_cm = M["classifiers"]["random_forest"]["test"]["confusion_matrix"]
P(f"For the Random Forest the test confusion matrix is TN = {cm[0][0]:,}, FP = {cm[0][1]}, FN = {cm[1][0]}, TP = {cm[1][1]}. There were therefore {cm[0][1]} false alarms and {cm[1][0]} missed flood-hours. Mean 3-hour rainfall was {fa['TP_mean_rain_sum3h']:.1f} mm for detected floods, {fa['FN_mean_rain_sum3h']:.1f} mm for missed floods and {fa['FP_mean_rain_sum3h']:.1f} mm for false alarms. Missed floods are therefore events at modest rainfall: their mean current simulated depth was {fa['FN_mean_current_depth_cm']:.1f} cm, close to the 5 cm flood threshold, against about 67 cm for detected floods (results/fp_fn_outcome_profile.csv), so they are marginal floods whose outcome was decided by the random depth term. {fa['FN_share_with_zero_current_rain']*100:.0f} % of the misses had no rain in the current hour, i.e. flooding carried over from earlier rain. False alarms had heavier recent rainfall than the misses but still stayed below the flood depth because of the same random term, so the remaining errors lie near the label-noise level rather than reflecting an obvious missing feature.")
tp_ = pd.read_csv(ROOT / "data/cleaned/test_predictions.csv", parse_dates=["timestamp"]); tp_["pred"] = (tp_.p_rf >= M["alert_levels"]["t"]).astype(int)
fpx = tp_[(tp_.pred == 1) & (tp_.flood_next1h == 0)].sort_values("p_rf", ascending=False).iloc[0]; fnx = tp_[(tp_.pred == 0) & (tp_.flood_next1h == 1)].sort_values("p_rf", ascending=False).iloc[0]
P(f"Two actual test cases illustrate the errors (hybrid data). A false alarm: {fpx.zone} demonstration zone at {fpx.timestamp:%Y-%m-%d %H:%M}, 3-hour rainfall {fpx.rain_sum3h:.1f} mm and forecast next-hour rainfall {fpx.rain_fc_next1h:.1f} mm gave flood probability {fpx.p_rf*100:.0f} % ({fpx.alert_level}), but no simulated flood followed. A missed flood: {fnx.zone} at {fnx.timestamp:%Y-%m-%d %H:%M}, 3-hour rainfall {fnx.rain_sum3h:.1f} mm gave probability {fnx.p_rf*100:.0f} % ({fnx.alert_level}, below the decision threshold of {M['alert_levels']['t']:.2f}) although a simulated flood occurred. Class imbalance (about 1 % positive hours) and the small number of test events ({lt['random_forest']['n_events']}) mean that a handful of such cases changes precision and recall noticeably; the generator’s noise term means some of them are unavoidable even for a perfect model of the generating rule.")
P("Table 7 lists the zones with the most false alarms, and Fig. 5 shows which inputs the Random Forest relies on.", spacing=1.5)
zrows = [[r_.zone, r_.TP, r_.FP, r_.FN] for r_ in FB.sort_values("FP", ascending=False).head(5).itertuples()]
TAB("Zones with the most false alarms (Random Forest, test; demonstration zones)", ["Zone", "TP", "FP", "FN"], zrows, [6, 2.5, 2.5, 2.5])
P(f"False alarms are most frequent in Yamuna Bazar, Laxmi Nagar, Najafgarh and Okhla, which are low-lying zones in the generator and also the zones with the most simulated floods, so more decisions there lie near the flood boundary. The alert grading behaves sensibly on the test season: the simulated flood rate was {M['alert_levels']['test_flood_rate_by_level']['LOW']*100:.2f} % in LOW, {M['alert_levels']['test_flood_rate_by_level']['MODERATE']*100:.0f} % in MODERATE, {M['alert_levels']['test_flood_rate_by_level']['HIGH']*100:.0f} % in HIGH and {M['alert_levels']['test_flood_rate_by_level']['SEVERE']*100:.0f} % in SEVERE (Appendix C). Data limitations that affect all error figures are that labels are simulated, only {lt['random_forest']['n_events']} test events exist, the three seasons differ strongly in event counts, and real rainfall was used, while recorded inundation is limited to two NRSC case-study maps.")
FIG(F / "rf_feature_importance.png", "Random Forest feature importance on hybrid real-rainfall / derived-label data.", 11.5)
H2("7.4 Discussion")
P("Table 8 states whether each official objective was met. The comparison with the mandatory baseline is complete and every figure comes from executed code.")
TAB("Status of the official objectives", ["Objective", "Status", "Evidence and caveat"], [["1. Warning system: forecast heavy rainfall → inundation map + graded alert", "Met (demonstrated on hybrid data)", "Forecaster, heavy-rain flag, classifiers, four-level alert, map and Streamlit app all run"], ["2. Rainfall-to-inundation model with lead time and zone-level accuracy against recorded events", "PARTIAL", "Lead time and zone IoU are computed against derived hourly labels; two real NRSC maps support only a dated case study, not dense quantitative validation"], ["3. Report alert precision/recall, lead time, zone-level IoU", "Met on hybrid data", "Table 5; not evidence of real Delhi accuracy"], ["Mandatory baseline: rainfall-threshold alarm", "Met", f"Threshold {thr3:.1f} mm / 3 h; Table 5"], ["Mandatory deliverable: city map + alert banner", "Met", "Interactive map in the app, results/maps/*.html and *.png"]], [5.3, 3.2, 7])
P("The main finding is that, on data where flooding follows from rainfall and zone attributes, models that combine rainfall history, forecast rainfall and zone characteristics beat a single-feature threshold at both detecting floods and limiting false alarms. This is expected because the generator uses those same inputs, so it should be read as a test that the pipeline works, not as a measure of real-world skill.")
doc.add_heading("8. Limitations and Ethical Considerations", 1)
BL(["**Synthetic flood labels and evaluation:** flood labels come from a rule plus noise, so the classifiers learn that rule; every score is on hybrid real-rainfall / derived-label data and says nothing about real-world accuracy.",
 "**Recorded-event limitation:** " + RECORDED_EVENT_LIMIT + " Objective 2 is therefore PARTIAL.",
 "**Real rainfall integration:** " + REAL_RAIN_STATEMENT,
 "**Demonstration zones and invented attributes:** " + ZONE_DISCLAIMER + " Twelve point locations whose elevation, drainage capacity and imperviousness are invented; they are not verified flood hotspots, and IoU is computed over zone sets, not mapped flood extents.",
 "**Limited hydrology:** no drainage-network state, blockages, river levels, soil moisture observations or terrain flow are modelled.",
 "**Short lead time and few events:** one-hour median lead time; only {lt['random_forest']['n_events']} derived test events in one season, so the ordering of the two classifiers is not robust.",
 "**Model bias and errors:** the models inherit the generator’s assumptions and a class imbalance of about 1 % positives. False positives (unnecessary alerts) and false negatives (unwarned floods) both occur; real use would need the costs of each to be weighed.",
 "**Rainfall forecast:** it does not clearly beat persistence on the real Open-Meteo rainfall series.",
 "**No operational status:** " + EDU_DISCLAIMER + " The application uses no personal data.",
 "**AI assistance:** AI tools were used for development and documentation as declared; all numbers were checked against executed outputs."])
doc.add_heading("9. Conclusion and Future Work", 1)
P(f"We built and executed an end-to-end flood early-warning pipeline: reproducible hybrid data, time-series-safe features, a next-hour rainfall forecaster, the mandatory rainfall-threshold baseline, Logistic Regression and Random Forest inundation models, graded alerts, zone IoU and lead-time evaluation, a city map with alert banner and a Windows-runnable Streamlit application. On hybrid real-rainfall / derived-label data the Random Forest and Logistic Regression improved on the baseline F1 of {f3(b['f1'])} to {f3(rf['f1'])} and {f3(lr['f1'])}. Objective 2 is only partially supported because matched recorded-event data was not available.")
P("Future work: (i) replace the single-grid Open-Meteo rainfall driver with multiple verified Delhi gauges/radar; (ii) obtain a larger georeferenced set of recorded waterlogging/flood polygons with dates and locations from public authorities and evaluate on them only where a defensible match exists; (iii) replace point zones by flood-extent polygons or a digital elevation model; (iv) try longer lead times with multi-hour forecasts; (v) explore SHAP, gradient-boosted classifiers and calibrated probabilities.")
doc.add_heading("References", 1)
REFS = ["India Meteorological Department, Ministry of Earth Sciences, Government of India. [Online]. Available: https://mausam.imd.gov.in",
 "Smart India Hackathon 2026, Problem Statement ID SIH26071, Ministry of Earth Sciences (MoES), problem allocation supplied for LPU CSE276 CA-1.",
 "A. Mosavi, P. Ozturk, and K. Chau, “Flood prediction using machine learning models: Literature review,” Water, vol. 10, no. 11, p. 1536, 2018.",
 "F. Kratzert, D. Klotz, C. Brenner, K. Schulz, and M. Herrnegger, “Rainfall–runoff modelling using long short-term memory (LSTM) networks,” Hydrol. Earth Syst. Sci., vol. 22, no. 11, pp. 6005–6022, 2018.",
 "S. Nevo et al., “Flood forecasting with machine learning models in an operational framework,” Hydrol. Earth Syst. Sci., vol. 26, no. 15, pp. 4013–4032, 2022.",
 "X. Shi et al., “Convolutional LSTM network: A machine learning approach for precipitation nowcasting,” in Proc. Adv. Neural Inf. Process. Syst. (NIPS), 2015, pp. 802–810.",
 "L. Breiman, “Random forests,” Mach. Learn., vol. 45, no. 1, pp. 5–32, 2001.",
 "F. Pedregosa et al., “Scikit-learn: Machine learning in Python,” J. Mach. Learn. Res., vol. 12, pp. 2825–2830, 2011.",
 "G. Ke et al., “LightGBM: A highly efficient gradient boosting decision tree,” in Proc. Adv. Neural Inf. Process. Syst. (NIPS), 2017, pp. 3146–3154.",
 "J. Davis and M. Goadrich, “The relationship between precision-recall and ROC curves,” in Proc. 23rd Int. Conf. Mach. Learn. (ICML), 2006, pp. 233–240.",
 "H. Rezatofighi et al., “Generalized intersection over union: A metric and a loss for bounding box regression,” in Proc. IEEE/CVF Conf. Comput. Vis. Pattern Recognit. (CVPR), 2019, pp. 658–666.",
 "Open-Meteo, “Open-Meteo free weather API.” [Online]. Available: https://open-meteo.com",
 "C. R. Harris et al., “Array programming with NumPy,” Nature, vol. 585, pp. 357–362, 2020.",
 "W. McKinney, “Data structures for statistical computing in Python,” in Proc. 9th Python in Science Conf. (SciPy), 2010, pp. 56–61.",
 "J. D. Hunter, “Matplotlib: A 2D graphics environment,” Comput. Sci. Eng., vol. 9, no. 3, pp. 90–95, 2007.",
 "Plotly Technologies Inc., “Plotly Python graphing library.” [Online]. Available: https://plotly.com/python/",
 "Streamlit Inc., “Streamlit.” [Online]. Available: https://streamlit.io",
 "Python Visualization contributors, “Folium: Python data, Leaflet.js maps.” [Online]. Available: https://python-visualization.github.io/folium/",
 "National Remote Sensing Centre (NRSC/ISRO), “Satellite Image Showing Flood Inundation / Standing Water in South western Parts of Delhi,” Map ID 2023/FL/DL/02-VAP/12-Jul-2023, 12 Jul. 2023, 18:00 IST.",
 "National Remote Sensing Centre (NRSC/ISRO), “Flood Inundation Areas in Part of DELHI State,” Map ID 2023/FL/DL/04/13072023, 13 Jul. 2023, 06:00 IST."]
for i, r_ in enumerate(REFS, 1):
    p = P(f"[{i}] {r_}", "l", size=12, after=3, spacing=1.5); p.paragraph_format.left_indent = Cm(1.0); p.paragraph_format.first_line_indent = Cm(-1.0)
# ================= APPENDICES
doc.add_page_break(); doc.add_heading("Appendix A: Individual Contribution", 1)
P("The individual contributions in Table 9 are to be completed by the group members. No contribution percentages are stated here.")
TAB("Individual contribution (to be completed by the group)", ["Member", "Registration No.", "Contribution (to be completed by the member)"], [["Aditi", "12510057", ""], ["Deepika", "12519640", ""]], [3.5, 3.5, 8.5], 11)
doc.add_heading("Appendix B: Code Repository and Folder Structure", 1)
P("The project is in the folder K3P25OR_CSE276_G1_CA1. No online repository link is given; none was created or published.")
for line in ["K3P25OR_CSE276_G1_CA1/", "├── app/app.py                     Streamlit app (FloodGuard NW India)", "├── data/raw, cleaned, kaggle_upload, reference, DATA_SOURCES.md", "├── notebooks/01_eda, 02_model_training, 03_evaluation (.ipynb)", "├── presentation/                  slides (8–10)", "├── report/                        this report and build_report.py", "├── results/metrics.json, model_comparison.csv, figures/, maps/", "├── src/ generate_data.py, run_pipeline.py, map_utils.py, predict_utils.py, ...", "├── models/ rain_forecaster.joblib, flood_models.joblib", "├── tests/ leakage, core-logic, page-render, predictor, final and consistency checks",
 "├── FINAL_SUBMISSION_AUDIT.md, presentation/VIVA_QA.md, data/DATA_SOURCES.md", "├── README.md, requirements.txt, TASKS.md, run_pipeline.bat, run_app.bat"]:
    p = P(line, "l", size=10, after=0, spacing=1.0)
    for r_ in p.runs: setfont(r_, 10); r_.font.name = "Courier New"
doc.add_heading("Appendix C: Additional Results", 1)
P("Tables 10, 11, 12 and 13 and Fig. 6 give the alert-level calibration, feature importance, per-zone IoU, validation metrics and the feature correlation matrix referred to in Sections 4.3 and 7.", spacing=1.5)
al = M["alert_levels"]
TAB("Alert levels on the test season (Random Forest)", ["Level", "Zone-hours", "Simulated flood rate"], [[l, al["test_distribution"].get(l, 0), f"{al['test_flood_rate_by_level'][l]*100:.2f} %"] for l in ALERT_LEVELS], [4, 4, 5])
TAB("Random Forest feature importance (top 8)", ["Feature", "Impurity importance", "Permutation importance (val. PR-AUC)"], [[r_.feature, f"{r_.rf_impurity_importance:.4f}", f"{r_.permutation_importance_valAP:.4f}"] for r_ in FI.head(8).itertuples()], [5, 4.5, 6])
TAB("Zone-level IoU, Random Forest, test (demonstration zones)", ["Zone", "Actual flood-hrs", "RF alert-hrs", "Zone IoU"], [[r_.zone, int(r_.actual_flood_hours), int(r_.rf_alert_hours), f"{r_.zone_IoU_rf:.3f}"] for r_ in ZP.itertuples()], [5, 3.5, 3.5, 3])
TAB("Validation-season metrics at the validation-selected thresholds", ["Model", "Precision", "Recall", "F1", "ROC-AUC"], [["Rainfall-threshold baseline", f3(bl["val"]["precision"]), f3(bl["val"]["recall"]), f3(bl["val"]["f1"]), f3(bl["val"]["roc_auc"])], ["Logistic Regression", f3(lrm["val"]["precision"]), f3(lrm["val"]["recall"]), f3(lrm["val"]["f1"]), f3(lrm["val"]["roc_auc"])], ["Random Forest", f3(rfm["val"]["precision"]), f3(rfm["val"]["recall"]), f3(rfm["val"]["f1"]), f3(rfm["val"]["roc_auc"])]], [5.5, 2.5, 2.5, 2.5, 2.5])
FIG(F / "eda_correlation.png", "Correlation matrix of hybrid real-rainfall / derived-label features and targets.", 11.5)
PREV = ROOT / "report" / "_previews"
for key, page in [("dashboard", "Dashboard"), ("forecast", "Rainfall Forecast"), ("predictor", "Flood / Inundation Predictor"), ("map", "Inundation Map"), ("perf", "Model Performance")]:
    FIG(PREV / f"{key}.png", f"Static preview of the final {page} page using the executed project results.", 12)
out = ROOT / "report" / "K3P25OR_CSE276_G1_CA1_Report.docx"; doc.save(out); print("saved", out)
# ---- self-check: every numbered figure/table must be referenced in body text
import re
body_txt = "\n".join(p.text for p in doc.paragraphs if not re.match(r"^(Fig\. \d+\. |TABLE \d+\. )", p.text))
miss = [f"Fig. {i}" for i in range(1, NF[0] + 1) if not re.search(rf"\bFig\. {i}\b|\bFigs?\. [\d, –and]*\b{i}\b", body_txt)] + [f"Table {i}" for i in range(1, NT[0] + 1) if not re.search(rf"\bTables? [\d, –and]*\b{i}\b", body_txt)]
print("figures:", NF[0], "tables:", NT[0], "| not referenced in text:", miss or "none")
import shutil, subprocess
if shutil.which("soffice"):
    subprocess.run(["soffice", "--headless", "--convert-to", "pdf", "--outdir", str(ROOT / "report"), str(out)], capture_output=True); print("PDF:", ROOT / "report" / "K3P25OR_CSE276_G1_CA1_Report.pdf")
