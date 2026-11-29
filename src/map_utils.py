"""Shared map builder (used by the pipeline AND the Streamlit app) so map results never diverge.
Zones are DEMONSTRATION ZONES named after Delhi localities - not official administrative boundaries."""
import numpy as np, plotly.express as px
from config import ALERT_LEVELS, ZONE_DISCLAIMER
COL = {"LOW": "#22c55e", "MODERATE": "#facc15", "HIGH": "#fb923c", "SEVERE": "#ef4444"}

def build_map(snap, title, height=640, highlight=None):
    s = snap.copy()
    s["size"] = np.clip(s.p_rf * 40 + 12, 12, 52)
    s["inundation"] = np.where(s.pred_rf == 1, "YES", "NO")
    s["prob_txt"] = (s.p_rf * 100).round(1).astype(str) + " %"
    s["rain_txt"] = s.rain_fc_next1h.round(1).astype(str) + " mm (next 1 h)"
    fig = px.scatter_map(s, lat="lat", lon="lon", color="alert_level", size="size", color_discrete_map=COL,
                         category_orders={"alert_level": ALERT_LEVELS}, zoom=9.6, map_style="carto-darkmatter",
                         custom_data=["zone", "rain_txt", "prob_txt", "inundation", "alert_level"])
    fig.update_traces(hovertemplate="<b>%{customdata[0]}</b> (demonstration zone)<br>Predicted rainfall: %{customdata[1]}"
                      "<br>Flood probability: %{customdata[2]}<br>Inundation predicted: %{customdata[3]}"
                      "<br>Alert level: %{customdata[4]}<extra></extra>")
    top = s.sort_values("p_rf", ascending=False).iloc[0]
    fig.update_layout(template="plotly_dark", height=height, margin=dict(l=0, r=0, t=70, b=0), legend_title_text="Alert level",
        annotations=[dict(x=0.0, y=1.0, xref="paper", yref="paper", xanchor="left", yanchor="bottom", showarrow=False, align="left",
            bgcolor=COL[top.alert_level], font=dict(color=("#ffffff" if top.alert_level == "SEVERE" else "#111827"), size=15),
            text=f"<b>{top.alert_level} ALERT</b> — highest risk: {top.zone} ({top.p_rf*100:.0f} %) · {title}"),
            dict(x=1.0, y=0.0, xref="paper", yref="paper", xanchor="right", yanchor="bottom", showarrow=False,
                 text=ZONE_DISCLAIMER, font=dict(size=10, color="#c9d1d9"), bgcolor="rgba(0,0,0,0.5)")])
    return fig
