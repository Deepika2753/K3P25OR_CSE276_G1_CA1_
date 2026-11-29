"""UI layer for FloodGuard NW India: theme, cards, banners, Plotly template and Folium map. No modelling logic here."""
import html
import plotly.graph_objects as go, plotly.io as pio
import streamlit as st
import streamlit.components.v1 as components

LEVEL_COL = {"LOW": "#22c55e", "MODERATE": "#facc15", "HIGH": "#fb923c", "SEVERE": "#ef4444"}
LEVEL_TXT = {"LOW": "#052e16", "MODERATE": "#422006", "HIGH": "#431407", "SEVERE": "#ffffff"}
BG, PANEL, BORDER, CYAN, MUTED, TEXT = "#0b1220", "#111c33", "#22314f", "#22d3ee", "#94a3b8", "#e2e8f0"
FONT = "'Segoe UI','Inter',system-ui,-apple-system,Roboto,Arial,sans-serif"

# ---- Plotly default template
_t = go.layout.Template(pio.templates["plotly_dark"])
_t.layout.update(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="#0e1830", font=dict(family=FONT, color="#cbd5e1", size=12),
                 colorway=["#22d3ee", "#fb923c", "#a78bfa", "#22c55e", "#facc15", "#ef4444"],
                 xaxis=dict(gridcolor="#1c2a47", zerolinecolor="#1c2a47", linecolor=BORDER), yaxis=dict(gridcolor="#1c2a47", zerolinecolor="#1c2a47", linecolor=BORDER),
                 legend=dict(orientation="h", y=1.12, x=0, bgcolor="rgba(0,0,0,0)"), margin=dict(l=10, r=10, t=50, b=10),
                 title=dict(font=dict(size=15, color=TEXT), x=0.01))
pio.templates["floodguard"] = _t; pio.templates.default = "floodguard"

CSS = f"""<style>
html, body, [class*="css"], .stApp {{ font-family: {FONT}; }}
.stApp {{ background: radial-gradient(1200px 600px at 10% -10%, #12254a 0%, {BG} 55%) fixed; color: {TEXT}; }}
.block-container {{ padding-top: 1.4rem; padding-bottom: 2rem; max-width: 1500px; }}
header[data-testid="stHeader"] {{ background: transparent; }}
[data-testid="stSidebar"] {{ background: linear-gradient(180deg,#0a1428 0%,#0d1b36 100%); border-right: 1px solid {BORDER}; }}
[data-testid="stSidebar"] .stRadio > label {{ display:none; }}
[data-testid="stSidebar"] .stRadio div[role="radiogroup"] > label {{ padding: 8px 12px; border-radius: 10px; margin-bottom: 2px; border: 1px solid transparent; }}
[data-testid="stSidebar"] .stRadio div[role="radiogroup"] > label:hover {{ background: #122241; border-color: {BORDER}; }}
h1, h2, h3, h4 {{ letter-spacing: .2px; color: {TEXT}; }}
.fg-title {{ font-size: 2.2rem; font-weight: 800; line-height: 1.1; background: linear-gradient(90deg,#e0f2fe,{CYAN}); -webkit-background-clip: text; background-clip: text; color: transparent; margin: 0; }}
.fg-sub {{ color: {MUTED}; font-size: 1.02rem; margin: 4px 0 10px 0; }}
.pill {{ display:inline-block; padding: 3px 11px; border-radius: 999px; font-size: .72rem; font-weight: 700; letter-spacing: .6px; margin: 0 6px 6px 0; border: 1px solid {BORDER}; }}
.pill.synth {{ background:#2e1065; color:#ddd6fe; border-color:#5b21b6; }} .pill.pred {{ background:#083344; color:#a5f3fc; border-color:#0e7490; }}
.pill.sim {{ background:#422006; color:#fde68a; border-color:#a16207; }} .pill.user {{ background:#052e16; color:#bbf7d0; border-color:#166534; }}
.kpi {{ background: linear-gradient(180deg,{PANEL},#0e182d); border: 1px solid {BORDER}; border-radius: 16px; padding: 14px 16px; height: 112px; box-shadow: 0 6px 18px rgba(0,0,0,.28); }}
.kpi .l {{ color: {MUTED}; font-size: .72rem; text-transform: uppercase; letter-spacing: .9px; font-weight: 600; }}
.kpi .v {{ color: #fff; font-size: 1.7rem; font-weight: 800; margin-top: 2px; line-height: 1.15; }}
.kpi .s {{ color: {MUTED}; font-size: .78rem; margin-top: 2px; }}
.panel {{ background: {PANEL}; border: 1px solid {BORDER}; border-radius: 16px; padding: 14px 16px; box-shadow: 0 6px 18px rgba(0,0,0,.25); }}
.sec {{ font-size: 1.05rem; font-weight: 700; color: {TEXT}; margin: 14px 0 6px 0; }}
.sec small {{ color: {MUTED}; font-weight: 400; margin-left: 8px; font-size: .8rem; }}
.banner {{ border-radius: 14px; padding: 14px 20px; display:flex; align-items:center; gap:14px; margin: 8px 0 14px 0; box-shadow: 0 8px 22px rgba(0,0,0,.35); }}
.banner .lv {{ font-size: 1.35rem; font-weight: 900; letter-spacing: 1px; }} .banner .tx {{ font-size: 1rem; font-weight: 600; opacity: .95; }}
.flow {{ display:flex; flex-wrap:wrap; gap:6px; align-items:stretch; margin: 6px 0 4px 0; }}
.node {{ flex: 1 1 110px; background: {PANEL}; border: 1px solid {BORDER}; border-radius: 12px; padding: 8px 10px; text-align:center; position:relative; }}
.node .n {{ font-size:.66rem; color:{MUTED}; text-transform:uppercase; letter-spacing:.8px; }} .node .val {{ font-size:.95rem; font-weight:800; margin-top:2px; }}
.node.act {{ border-color: {CYAN}; box-shadow: 0 0 0 1px {CYAN}33 inset; }}
.arrow {{ color:{CYAN}; align-self:center; font-weight:800; }}
.chip {{ display:inline-block; padding:2px 9px; border-radius:8px; font-size:.7rem; font-weight:800; }}
.chip.good {{ background:#14532d; color:#bbf7d0; }} .chip.bad {{ background:#450a0a; color:#fecaca; }} .chip.eq {{ background:#1e293b; color:#cbd5e1; }}
.disc {{ color:#cbd5e1; font-size:.82rem; background:#0f1d38; border:1px dashed #2b4170; border-radius:10px; padding:6px 10px; display:inline-block; margin: 4px 0 8px 0; }}
[data-testid="stMetric"] {{ background: {PANEL}; border: 1px solid {BORDER}; border-radius: 14px; padding: 10px 14px; }}
[data-testid="stMetricLabel"] p {{ color: {MUTED}; text-transform: uppercase; font-size: .72rem; letter-spacing: .7px; }}
[data-testid="stMetricValue"] {{ font-weight: 800; }}
[data-testid="stDataFrame"] {{ border: 1px solid {BORDER}; border-radius: 12px; overflow: hidden; }}
.stButton > button, .stFormSubmitButton > button {{ border-radius: 10px; font-weight: 700; }}
div[data-baseweb="select"] > div {{ background: #0f1b34; border-color: {BORDER}; }}
.stTabs [data-baseweb="tab-list"] {{ gap: 6px; }} .stTabs [data-baseweb="tab"] {{ background: {PANEL}; border-radius: 10px 10px 0 0; padding: 8px 16px; }}
</style>"""

def inject(): st.markdown(CSS, unsafe_allow_html=True)
def pill(text, kind="synth"): return f'<span class="pill {kind}">{html.escape(text)}</span>'
def header(title, sub, pills=()):
    st.markdown(f'<h1 class="fg-title">{html.escape(title)}</h1><div class="fg-sub">{html.escape(sub)}</div>' + "".join(pill(t, k) for t, k in pills), unsafe_allow_html=True)
def section(title, small=""): st.markdown(f'<div class="sec">{html.escape(title)}<small>{html.escape(small)}</small></div>', unsafe_allow_html=True)
def disclaimer(text): st.markdown(f'<span class="disc">{html.escape(text)}</span>', unsafe_allow_html=True)
def kpi(col, label, value, sub="", accent=None, dark_text=False):
    style = f"border-color:{accent};" if accent else ""
    vstyle = f"color:{accent};" if accent else ""
    col.markdown(f'<div class="kpi" style="{style}"><div class="l">{html.escape(label)}</div><div class="v" style="{vstyle}">{html.escape(str(value))}</div><div class="s">{html.escape(sub)}</div></div>', unsafe_allow_html=True)
def banner(level, text, sub=""):
    c, t = LEVEL_COL[level], LEVEL_TXT[level]
    st.markdown(f'<div class="banner" style="background:linear-gradient(90deg,{c},{c}cc);color:{t}"><div class="lv">⚠ {level} ALERT</div><div class="tx">{html.escape(text)}'
                f'{"<br><span style=font-weight:500;font-size:.85rem>" + html.escape(sub) + "</span>" if sub else ""}</div></div>', unsafe_allow_html=True)
def flow(nodes):
    """nodes: list of (label, value, color or None)"""
    parts = []
    for i, (n, v, c) in enumerate(nodes):
        parts.append(f'<div class="node act"><div class="n">{html.escape(n)}</div><div class="val" style="color:{c or "#fff"}">{html.escape(str(v))}</div></div>')
        if i < len(nodes) - 1: parts.append('<div class="arrow">→</div>')
    st.markdown('<div class="flow">' + "".join(parts) + "</div>", unsafe_allow_html=True)
def chip(kind, text): return f'<span class="chip {kind}">{text}</span>'

def folium_map(df, height=520, disclaimer_text="Demonstration zones — not official administrative boundaries."):
    """df columns: zone, lat, lon, p_rf, alert_level, pred_rf, rain_fc_next1h, factors (str). Returns nothing; renders in Streamlit."""
    import folium
    m = folium.Map(location=[28.62, 77.15], zoom_start=10, tiles="OpenStreetMap", control_scale=True)
    m.get_root().header.add_child(folium.Element("<style>.leaflet-tile-pane{filter:invert(1) hue-rotate(180deg) brightness(.92) contrast(.92) saturate(.55);} .leaflet-container{background:#0b1220;}</style>"))
    for r in df.itertuples():
        c = LEVEL_COL[r.alert_level]
        pop = (f'<div style="font-family:Segoe UI,Arial;min-width:230px;color:#0f172a"><div style="font-weight:800;font-size:14px">{html.escape(r.zone)}</div>'
               f'<div style="font-size:11px;color:#64748b;margin-bottom:6px">Demonstration zone</div>'
               f'<div style="background:{c};color:{LEVEL_TXT[r.alert_level]};padding:3px 8px;border-radius:6px;font-weight:800;display:inline-block;margin-bottom:6px">{r.alert_level}</div>'
               f'<table style="font-size:12px;border-collapse:collapse">'
               f'<tr><td style="padding:1px 8px 1px 0">Predicted rainfall (next 1 h)</td><td><b>{r.rain_fc_next1h:.1f} mm</b></td></tr>'
               f'<tr><td>Flood probability</td><td><b>{r.p_rf*100:.1f} %</b></td></tr>'
               f'<tr><td>Inundation predicted</td><td><b>{"YES" if r.pred_rf == 1 else "NO"}</b></td></tr></table>'
               f'<div style="font-size:11px;margin-top:6px"><b>Main factors:</b> {html.escape(r.factors)}</div></div>')
        folium.CircleMarker([r.lat, r.lon], radius=9 + 16 * float(r.p_rf), color="#ffffff", weight=1.5, fill=True, fill_color=c, fill_opacity=0.85,
                            popup=folium.Popup(pop, max_width=300), tooltip=f"{r.zone}: {r.alert_level} ({r.p_rf*100:.0f} %)").add_to(m)
    legend = ('<div style="position:fixed;bottom:22px;left:14px;z-index:9999;background:rgba(11,18,32,.92);border:1px solid #22314f;border-radius:10px;padding:8px 12px;color:#e2e8f0;font:12px Segoe UI,Arial">'
              + "".join(f'<div><span style="display:inline-block;width:11px;height:11px;border-radius:50%;background:{LEVEL_COL[k]};margin-right:6px"></span>{k}</div>' for k in LEVEL_COL)
              + f'<div style="margin-top:4px;color:#94a3b8;font-size:10px">{html.escape(disclaimer_text)}</div></div>')
    m.get_root().html.add_child(folium.Element(legend))
    page = m.get_root().render()
    if hasattr(st, "iframe"): st.iframe(page, height=height)      # newer Streamlit
    else: components.html(page, height=height)
