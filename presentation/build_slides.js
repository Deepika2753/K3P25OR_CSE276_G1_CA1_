// Builds K3P25OR_CSE276_G1_CA1_Slides.pptx. All numbers are read from results/ (executed code).
const pptxgen = require("pptxgenjs"); const fs = require("fs"); const path = require("path");
const ROOT = path.resolve(__dirname, ".."); const M = JSON.parse(fs.readFileSync(path.join(ROOT, "results/metrics.json")));
const F = (p) => path.join(ROOT, "results", p);
const kf = path.join(ROOT, "data", "KAGGLE_URL.txt"); const KAGGLE = fs.existsSync(kf) && fs.readFileSync(kf, "utf8").trim() ? fs.readFileSync(kf, "utf8").trim() : "ADD_AFTER_KAGGLE_UPLOAD";
const T = (m) => m.test, b = T(M.baseline_threshold_alarm), l = T(M.classifiers.logreg), r = T(M.classifiers.random_forest), z = M.zone_iou, lt = M.lead_time, rn = M.rain_forecast;
const f3 = (x) => x.toFixed(3);
const BG = "0E1117", CARD = "161B22", TX = "E6EDF3", MUT = "9DA7B3", BLUE = "58A6FF", ORG = "F0883E", RED = "F85149", GRN = "3FB950", PUR = "A371F7";
const FONT = "Arial";
const pres = new pptxgen(); pres.layout = "LAYOUT_16x9"; pres.title = "FloodGuard NW India";
pres.defineSlideMaster({ title: "DARK", background: { color: BG }, slideNumber: { x: 9.3, y: 5.25, color: MUT, fontFace: FONT, fontSize: 10 } });
function title(s, t, sub) {
  s.addText(t, { x: 0.5, y: 0.3, w: 9, h: 0.7, fontFace: FONT, fontSize: 30, bold: true, color: TX, margin: 0 });
  if (sub) s.addText(sub, { x: 0.5, y: 0.95, w: 9, h: 0.35, fontFace: FONT, fontSize: 13, color: MUT, margin: 0 });
}
function card(s, x, y, w, h, head, body, col) {
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, fill: { color: CARD }, line: { color: "30363D", width: 1 }, rectRadius: 0.12 });
  s.addShape(pres.shapes.OVAL, { x: x + 0.2, y: y + 0.2, w: 0.38, h: 0.38, fill: { color: col }, line: { color: col } });
  s.addText(head, { x: x + 0.7, y: y + 0.15, w: w - 0.85, h: 0.48, fontFace: FONT, fontSize: 15, bold: true, color: TX, margin: 0, valign: "middle" });
  s.addText(body, { x: x + 0.2, y: y + 0.75, w: w - 0.4, h: h - 0.9, fontFace: FONT, fontSize: 15, color: TX, margin: 0, valign: "top", paraSpaceAfter: 6 });
}
const SYN = "Hybrid evaluation: REAL Open-Meteo rainfall/weather with synthetic educational inundation labels.";
function foot(s) { s.addText(SYN, { x: 0.5, y: 5.25, w: 6, h: 0.25, fontFace: FONT, fontSize: 10, color: MUT, margin: 0 }); }

// 1 Title
let s = pres.addSlide({ masterName: "DARK" });
s.addText("FloodGuard NW India", { x: 0.6, y: 1.0, w: 8.8, h: 0.9, fontFace: FONT, fontSize: 44, bold: true, color: TX, margin: 0 });
s.addText("Heavy Rainfall Early Warning and Urban Inundation Prediction", { x: 0.6, y: 1.9, w: 8.8, h: 0.6, fontFace: FONT, fontSize: 22, color: BLUE, margin: 0 });
s.addText([{ text: "CSE276 – Artificial Intelligence · Lovely Professional University", options: { breakLine: true } }, { text: "Section K3P25OR · Group G1", options: { breakLine: true } },
  { text: "Aditi — 12510057 — RK3P25ORB64", options: { breakLine: true } }, { text: "Deepika — 12519640 — RK3P25ORB32" }],
  { x: 0.6, y: 3.0, w: 8.8, h: 1.5, fontFace: FONT, fontSize: 16, color: TX, margin: 0, paraSpaceAfter: 4 });
s.addText(SYN, { x: 0.6, y: 4.9, w: 8.8, h: 0.3, fontFace: FONT, fontSize: 12, color: ORG, margin: 0 });
s.addNotes("Introduce the group, the course and the project title. About 20 seconds.");

// 2 Problem
s = pres.addSlide({ masterName: "DARK" }); title(s, "Rain is warned. Standing water is not", "The problem and who benefits");
s.addText("“Warnings are issued for rainfall but not for where water will actually stand, so cities evacuate the wrong streets or none at all.”", { x: 0.5, y: 1.5, w: 9, h: 0.9, fontFace: FONT, fontSize: 17, italic: true, color: TX, margin: 0 });
card(s, 0.5, 2.6, 2.85, 2.4, "Drainage & public works", "Send crews to the streets that will actually hold water.", BLUE);
card(s, 3.6, 2.6, 2.85, 2.4, "Traffic & disaster response", "Close the right underpasses, evacuate the right areas.", ORG);
card(s, 6.7, 2.6, 2.8, 2.4, "Residents & commuters", "A graded alert: LOW to SEVERE, per location.", GRN); foot(s);
s.addNotes("The gap: rainfall warnings are area-wide, but harm happens at specific streets. Beneficiaries: municipal bodies, responders, residents.");

// 3 SIH source
s = pres.addSlide({ masterName: "DARK" }); title(s, "Where the problem comes from");
const rows3 = [["Smart India Hackathon 2026", "Problem Statement ID SIH26071"], ["Organisation", "Ministry of Earth Sciences (MoES)"], ["Course allocation", "CSE276 CA-1 · Section K3P25OR · Group G1"], ["Mandatory baseline", "Rainfall-threshold alarm"], ["Mandatory deliverable", "City map with predicted inundation zones and alert banner"]];
s.addTable(rows3.map((x) => [{ text: x[0], options: { bold: true, color: BLUE, fill: { color: CARD } } }, { text: x[1], options: { color: TX, fill: { color: CARD } } }]), { x: 0.5, y: 1.4, w: 9, colW: [3, 6], fontFace: FONT, fontSize: 16, border: { type: "solid", pt: 1, color: "30363D" }, rowH: 0.6 });
foot(s); s.addNotes("Source of the problem and what is mandatory. SIH26071, MoES.");

// 4 Objectives
s = pres.addSlide({ masterName: "DARK" }); title(s, "Official objectives", "Unchanged from the problem statement");
const objs = ["Build a warning system that forecasts heavy rainfall and converts it into a predicted inundation map with a graded alert.", "Produce a rainfall-to-inundation model with alert lead time and zone-level accuracy against recorded events.", "Report alert precision/recall on flood events, lead time, zone-level IoU."];
objs.forEach((o, i) => { const y = 1.5 + i * 1.15;
  s.addShape(pres.shapes.OVAL, { x: 0.5, y: y + 0.1, w: 0.6, h: 0.6, fill: { color: [BLUE, ORG, GRN][i] }, line: { color: [BLUE, ORG, GRN][i] } });
  s.addText(String(i + 1), { x: 0.5, y: y + 0.1, w: 0.6, h: 0.6, fontFace: FONT, fontSize: 20, bold: true, color: BG, align: "center", valign: "middle", margin: 0 });
  s.addText(o, { x: 1.35, y, w: 8.1, h: 0.8, fontFace: FONT, fontSize: 16, color: TX, margin: 0, valign: "middle" }); });
foot(s); s.addNotes("Read the three objectives. Objective 2 mentions recorded events: we could only partially support that, see limitations.");

// 5 Dataset + EDA + Kaggle
s = pres.addSlide({ masterName: "DARK" }); title(s, "Dataset and EDA: real rainfall + transparent derived labels", "Open-Meteo 2021–2025 rainfall/weather integrated");
card(s, 0.5, 1.4, 3.7, 2.2, "Real rainfall + derived labels", `Open-Meteo 2021–2025 · ${M.validation.flood_rows.toLocaleString('en-US')} zone-hours total\n12 demonstration zones\nSplit: 2021–22 / 2023 / 2024`, PUR);
card(s, 0.5, 3.7, 3.7, 1.45, "Real recorded observations", "NRSC/ISRO maps · 12–13 Jul 2023", ORG);
s.addImage({ path: F("figures/eda_overview.png"), x: 4.4, y: 1.4, w: 5.1, h: 5.1 * 8 / 13 });
s.addText("Real-data source: Open-Meteo CSV + NRSC/ISRO maps", { x: 4.4, y: 4.7, w: 5.1, h: 0.4, fontFace: FONT, fontSize: 12, color: BLUE, margin: 0 });
foot(s); s.addNotes("Rainfall/weather is real Open-Meteo data; inundation labels remain derived/synthetic. EDA uses real Open-Meteo rainfall; zone-risk differences come from educational attributes. NRSC maps provide real-event case-study evidence.");

// 6 Method
s = pres.addSlide({ masterName: "DARK" }); title(s, "Method and mandatory baseline");
card(s, 0.5, 1.2, 2.85, 3.8, "Baseline", `Rainfall-threshold alarm: 3 h rain ≥ ${M.heavy_rain_threshold.selected_mm_3h.toFixed(1)} mm (chosen on validation)`, ORG);
card(s, 3.6, 1.2, 2.85, 3.8, "Forecast", "Next-1-hour rain: HistGradientBoosting vs persistence (MAE, RMSE). Per-station, past-only features.", BLUE);
card(s, 6.7, 1.2, 2.8, 3.8, "Inundation", "Logistic Regression and Random Forest → probability → YES/NO → LOW / MODERATE / HIGH / SEVERE", GRN); foot(s);
s.addNotes("Baseline is a single-feature threshold. The models add rainfall history, forecast rain and zone attributes. No future leakage: chronological split, scaler fit on train only.");

// 7 Architecture
s = pres.addSlide({ masterName: "DARK" }); title(s, "System architecture");
s.addImage({ path: F("figures/architecture.png"), x: 0.5, y: 1.2, w: 9, h: 9 * 561 / 1308 }); foot(s);
s.addNotes("Data to features to forecast, baseline and classifiers, graded alert, evaluation, then app and map.");

// 8 Results
s = pres.addSlide({ masterName: "DARK" }); title(s, "Results against the baseline", "Test monsoon 2024 · " + SYN);
const H = (t) => ({ text: t, options: { bold: true, color: BG, fill: { color: BLUE }, align: "center" } });
const C = (t, hl) => ({ text: t, options: { color: TX, fill: { color: CARD }, align: "center", bold: !!hl } });
const row = (n, m, k, hl) => [{ text: n, options: { color: TX, fill: { color: CARD }, bold: true } }, C(f3(m.precision), hl), C(f3(m.recall), hl), C(f3(m.f1), hl), C(f3(z[k].pooled_IoU), hl), C(`${lt[k].events_detected}/${lt[k].n_events}`, hl), C(`${lt[k].lead_time_h_median} h`, hl)];
s.addTable([["Model", "Precision", "Recall", "F1", "Zone IoU", "Events found", "Median lead"].map(H), row("Rainfall-threshold baseline", b, "threshold_baseline"), row("Logistic Regression", l, "logreg"), row("Random Forest", r, "random_forest")],
  { x: 0.5, y: 1.5, w: 9, colW: [2.6, 1.1, 0.9, 0.8, 1.0, 1.4, 1.2], fontFace: FONT, fontSize: 12, border: { type: "solid", pt: 1, color: "30363D" }, rowH: 0.45 });
s.addChart(pres.charts.BAR, [{ name: "F1", labels: ["Baseline", "Logistic Reg.", "Random Forest"], values: [b.f1, l.f1, r.f1] }], { x: 0.5, y: 3.5, w: 4.3, h: 1.7, barDir: "col", chartColors: [BLUE], catAxisLabelColor: TX, valAxisLabelColor: TX, catAxisLabelFontSize: 10, valAxisLabelFontSize: 10, valGridLine: { color: "30363D", size: 0.5 }, showValue: true, dataLabelFormatCode: "0.000", dataLabelColor: TX, dataLabelFontSize: 10, showLegend: false, valAxisMaxVal: 1, valAxisMinVal: 0, showTitle: true, title: "F1 (test)", titleColor: TX, titleFontSize: 11 });
s.addText([{ text: `Rain forecast (test MAE): persistence ${f3(rn.persistence.test.MAE)} vs AI ${f3(rn.test.MAE)}`, options: { breakLine: true } }, { text: "The AI forecaster does not clearly beat persistence.", options: { color: ORG } }],
  { x: 5.1, y: 3.7, w: 4.4, h: 1.2, fontFace: FONT, fontSize: 13, color: TX, margin: 0, paraSpaceAfter: 6, valign: "top" });
s.addNotes(`Both models beat the threshold baseline on precision, recall, F1 and IoU. Median lead time is 1 hour for all, because the simulated flood responds within the hour. Be honest that the forecaster does not clearly beat persistence. Validation F1 was higher for Random Forest (${f3(M.classifiers.random_forest.val.f1)}) than Logistic Regression (${f3(M.classifiers.logreg.val.f1)}); on the test season the order flips.`);

// 9 Demo
s = pres.addSlide({ masterName: "DARK" }); title(s, "Live demo / screenshots", "Streamlit app: run_app.bat  (streamlit run app\\app.py)");
s.addImage({ path: F("maps/delhi_inundation_map.png"), x: 0.5, y: 1.4, w: 3.8, h: 3.8 * 7.5 / 8.5 });
const pu = JSON.parse(fs.readFileSync(path.join(ROOT, "results/predictor_scenarios.json")));
s.addTable([["Scenario", "Prob.", "Alert"].map(H)].concat(pu.map((x) => [{ text: x.name, options: { color: TX, fill: { color: CARD } } }, C(x.prob), { text: x.level, options: { bold: true, color: BG, fill: { color: { LOW: GRN, MODERATE: "D29922", HIGH: ORG, SEVERE: RED }[x.level] }, align: "center" } }])),
  { x: 4.6, y: 1.5, w: 4.9, colW: [2.3, 1.1, 1.5], fontFace: FONT, fontSize: 12, border: { type: "solid", pt: 1, color: "30363D" }, rowH: 0.42 });
s.addText("Demonstration zones — not official administrative boundaries. Predictor scenarios: Najafgarh demonstration zone, run through the real UI by an automated test.", { x: 4.6, y: 3.9, w: 4.9, h: 0.9, fontFace: FONT, fontSize: 11, color: MUT, margin: 0, valign: "top" });
foot(s); s.addNotes("Run the live demo here: Dashboard, Predictor (press Predict Flood Risk), Inundation Map with hover pop-ups. The image is the exported static map; the app can be demonstrated live from run_app.bat.");

// 10 Limitations
s = pres.addSlide({ masterName: "DARK" }); title(s, "Limitations and next steps");
card(s, 0.5, 1.3, 4.4, 3.2, "Limitations", "Derived inundation labels: classifier scores do not prove real Delhi accuracy\nObjective 2 PARTIAL: two NRSC maps are case-study evidence, not dense labels\nOne regional rainfall grid point replicated across virtual station labels", RED);
card(s, 5.1, 1.3, 4.4, 3.2, "Next steps", "Replace single-grid rainfall with multiple verified Delhi gauges/radar\nObtain georeferenced recorded flood polygons / larger event archive\nFlood-extent polygons / terrain, longer lead times", GRN);
s.addText("Educational university prototype. Predictions shown here must not replace official IMD, NDMA, DDMA, MoES or government emergency warnings.", { x: 0.5, y: 4.65, w: 9, h: 0.5, fontFace: FONT, fontSize: 12, color: ORG, margin: 0 });
foot(s); s.addNotes("Close with the honest limitations and the plan. Thank the audience; invite questions.");
pres.writeFile({ fileName: path.join(__dirname, "K3P25OR_CSE276_G1_CA1_Slides.pptx") }).then(() => console.log("saved"));
