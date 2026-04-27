"""
India AQI Intelligence Dashboard v2 — True Dot-Density Map
Run: streamlit run india_aqi_dashboard.py
Deps: pip install streamlit plotly pandas numpy shapely scipy
"""

import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from shapely.geometry import Polygon, Point
from shapely.validation import make_valid
from scipy.interpolate import RBFInterpolator

# ── Page config ────────────────────────────────────────────────────────
st.set_page_config(
    page_title="AQI India · Intelligence Dashboard",
    page_icon="🌿", layout="wide", initial_sidebar_state="expanded",
)

# ── Styles ─────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Space+Mono:wght@400;700&family=DM+Sans:wght@300;400;500;600;700&display=swap');
:root{--bg:#0b0c10;--card:#111318;--border:#1c2030;--mint:#c8f75e;
      --cyan:#22d3ee;--pink:#e879f9;--muted:#6b7280;--sub:#9ca3af;--text:#f0f2f5;--r:14px}
html,body,[data-testid="stAppViewContainer"]{background:var(--bg)!important;
  color:var(--text)!important;font-family:'DM Sans',sans-serif!important}
[data-testid="stSidebar"]{background:#0a0b10!important;border-right:1px solid var(--border)!important}
[data-testid="stSidebar"] *{color:var(--text)!important}
.kpi{background:var(--card);border:1px solid var(--border);border-radius:var(--r);
     padding:18px 20px;position:relative;overflow:hidden}
.kpi::before{content:'';position:absolute;top:0;left:0;width:100%;height:2px;
             background:linear-gradient(90deg,var(--mint),transparent)}
.kpi-label{font-size:.69rem;text-transform:uppercase;letter-spacing:1.3px;
           color:var(--muted);font-family:'Space Mono',monospace;margin-bottom:7px}
.kpi-val{font-size:2rem;font-weight:700;font-family:'Space Mono',monospace;line-height:1}
.kpi-sub{font-size:.72rem;color:var(--sub);margin-top:5px}
.sec{font-family:'Space Mono',monospace;font-size:.73rem;text-transform:uppercase;
     letter-spacing:2px;color:var(--muted);margin:20px 0 10px;
     display:flex;align-items:center;gap:10px}
.sec::after{content:'';flex:1;height:1px;background:var(--border)}
.card{background:var(--card);border:1px solid var(--border);
      border-radius:var(--r);padding:20px;margin-bottom:12px}
.header{background:linear-gradient(135deg,#0d0e16 0%,#121825 100%);
        border:1px solid var(--border);border-radius:var(--r);
        padding:22px 28px;margin-bottom:18px;position:relative;overflow:hidden}
.header::before{content:'';position:absolute;top:-50px;right:-50px;width:180px;height:180px;
                background:radial-gradient(circle,#c8f75e1a 0%,transparent 70%);border-radius:50%}
.htitle{font-family:'Space Mono',monospace;font-size:1.7rem;font-weight:700;
        background:linear-gradient(90deg,#c8f75e,#22d3ee,#e879f9);
        -webkit-background-clip:text;-webkit-text-fill-color:transparent;background-clip:text;margin:0}
.hsub{color:var(--muted);font-size:.82rem;margin-top:3px}
.badge{display:inline-flex;align-items:center;gap:5px;background:#c8f75e18;
       border:1px solid #c8f75e44;border-radius:20px;padding:4px 12px;font-size:.72rem;
       color:var(--mint);font-family:'Space Mono',monospace}
.dot{width:7px;height:7px;background:var(--mint);border-radius:50%;animation:pulse 2s infinite}
@keyframes pulse{0%,100%{opacity:1;transform:scale(1)}50%{opacity:.4;transform:scale(1.5)}}
#MainMenu,footer,header{visibility:hidden}
.block-container{padding-top:1rem!important}
::-webkit-scrollbar{width:4px}
::-webkit-scrollbar-track{background:var(--bg)}
::-webkit-scrollbar-thumb{background:#252830;border-radius:4px}
</style>""", unsafe_allow_html=True)

# ── Constants ──────────────────────────────────────────────────────────
CITIES = {
    "Delhi":         {"lat":28.61,"lon":77.21,"base":260,"region":"North"},
    "Mumbai":        {"lat":19.08,"lon":72.88,"base":140,"region":"West"},
    "Bengaluru":     {"lat":12.97,"lon":77.59,"base":105,"region":"South"},
    "Chennai":       {"lat":13.08,"lon":80.27,"base":115,"region":"South"},
    "Kolkata":       {"lat":22.57,"lon":88.36,"base":175,"region":"East"},
    "Hyderabad":     {"lat":17.39,"lon":78.49,"base":120,"region":"South"},
    "Pune":          {"lat":18.52,"lon":73.86,"base":110,"region":"West"},
    "Ahmedabad":     {"lat":23.02,"lon":72.57,"base":155,"region":"West"},
    "Jaipur":        {"lat":26.91,"lon":75.79,"base":190,"region":"North"},
    "Lucknow":       {"lat":26.85,"lon":80.95,"base":215,"region":"North"},
    "Chandigarh":    {"lat":30.73,"lon":76.78,"base":165,"region":"North"},
    "Patna":         {"lat":25.59,"lon":85.14,"base":235,"region":"East"},
    "Bhopal":        {"lat":23.26,"lon":77.41,"base":145,"region":"Central"},
    "Nagpur":        {"lat":21.15,"lon":79.09,"base":130,"region":"Central"},
    "Surat":         {"lat":21.17,"lon":72.83,"base":135,"region":"West"},
    "Visakhapatnam": {"lat":17.69,"lon":83.22,"base":100,"region":"South"},
    "Kochi":         {"lat":9.93, "lon":76.27,"base":85, "region":"South"},
    "Bhubaneswar":   {"lat":20.30,"lon":85.82,"base":125,"region":"East"},
    "Guwahati":      {"lat":26.14,"lon":91.74,"base":145,"region":"Northeast"},
    "Amritsar":      {"lat":31.63,"lon":74.87,"base":195,"region":"North"},
}

# India mainland polygon boundary (lon, lat)
INDIA_BOUNDARY = [
    (77.55,8.08),(77.67,8.96),(78.00,9.90),(79.21,10.34),(80.07,11.38),
    (80.29,12.09),(80.34,13.40),(80.24,14.79),(79.87,15.89),(80.49,16.93),
    (81.70,18.55),(82.19,19.57),(82.28,20.62),(83.72,21.66),(85.07,21.07),
    (86.16,20.70),(86.97,20.36),(87.03,21.53),(87.31,22.05),(88.12,22.68),
    (88.51,23.63),(88.73,24.24),(88.04,24.44),(88.63,25.18),(89.83,25.93),
    (89.92,25.27),(91.39,26.06),(92.03,26.83),(92.48,26.31),(93.33,26.29),
    (94.19,27.01),(95.12,26.57),(95.55,26.56),(96.52,27.28),(97.40,27.88),
    (97.13,28.26),(97.05,28.96),(96.60,29.45),(95.96,29.20),(94.62,29.32),
    (93.41,28.64),(92.50,27.90),(91.70,27.77),(91.26,28.04),(90.73,28.07),
    (90.37,28.08),(89.74,27.98),(88.81,27.30),(88.04,27.45),(86.83,27.91),
    (86.00,28.09),(84.24,28.84),(83.94,29.32),(83.18,29.62),(80.47,30.73),
    (79.72,30.88),(79.41,31.18),(79.05,31.49),(78.73,31.51),(78.46,32.00),
    (79.17,32.48),(78.91,34.32),(78.81,35.50),(77.80,35.49),(76.87,34.65),
    (75.76,34.50),(75.22,34.24),(74.83,34.55),(74.11,33.44),(74.55,33.26),
    (75.03,32.49),(74.40,32.27),(74.65,31.57),(73.45,29.97),(70.17,28.02),
    (68.72,27.91),(67.60,27.26),(67.79,28.01),(70.00,25.00),(68.17,22.83),
    (67.44,23.94),(67.14,24.66),(68.18,23.69),(68.84,23.56),(71.05,22.71),
    (70.06,22.24),(69.59,22.45),(68.80,21.00),(68.05,20.00),(70.58,21.63),
    (71.40,21.00),(72.17,20.06),(72.82,18.60),(73.01,17.42),(73.74,16.05),
    (73.45,15.25),(74.03,14.45),(74.60,13.58),(74.89,12.90),(75.50,12.00),
    (76.09,11.36),(76.89,10.36),(77.55,8.08)
]

PALETTE = [
    "#c8f75e","#22d3ee","#e879f9","#ff6b35","#ffd32a",
    "#2ed573","#a78bfa","#fb923c","#34d399","#f472b6",
    "#60a5fa","#facc15","#4ade80","#f87171","#38bdf8",
    "#c084fc","#fb7185","#a3e635","#67e8f9","#fde68a",
]

AQI_CSCALE = [
    [0.00,"#1a4d1a"],[0.15,"#2ed573"],[0.30,"#c8f75e"],
    [0.45,"#ffd32a"],[0.60,"#ff8c00"],[0.75,"#ff4757"],
    [0.88,"#c44dff"],[1.00,"#7f1d1d"],
]

def aqi_cat(v):
    if v<=50:  return "Good","#2ed573"
    if v<=100: return "Moderate","#ffd32a"
    if v<=150: return "Unhealthy*","#ff8c00"
    if v<=200: return "Unhealthy","#ff4757"
    if v<=300: return "V.Unhealthy","#c44dff"
    return "Hazardous","#7f1d1d"

def hex_to_rgba(hex_code, alpha):
    h = hex_code.lstrip("#")
    if len(h) == 6:
        return f"rgba({int(h[0:2], 16)}, {int(h[2:4], 16)}, {int(h[4:6], 16)}, {alpha})"
    return hex_code

def theme(fig, h=360):
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#9ca3af",family="DM Sans"), height=h,
        margin=dict(l=8,r=8,t=36,b=8),
        xaxis=dict(gridcolor="#1c2030",linecolor="#1c2030"),
        yaxis=dict(gridcolor="#1c2030",linecolor="#1c2030"),
        legend=dict(bgcolor="rgba(0,0,0,0)",bordercolor="#1c2030",borderwidth=1),
    )
    return fig

# ── Data generation ────────────────────────────────────────────────────
@st.cache_data
def generate_data():
    np.random.seed(42)
    rows = []
    dt_range = pd.date_range("2024-01-01","2024-04-30 21:00",freq="3h")
    for city, m in CITIES.items():
        b = m["base"]
        for dt in dt_range:
            seasonal = 1+0.20*np.cos((dt.month-1)*np.pi/6)
            weekly   = 1+0.05*(1 if dt.weekday()<5 else -0.5)
            hourly   = 1+0.15*np.sin((dt.hour-4)*np.pi/12)
            noise    = np.random.normal(0,0.08)
            aqi = max(20,int(b*seasonal*weekly*hourly*(1+noise)))
            rows.append({
                "City":city,"Region":m["region"],"Lat":m["lat"],"Lon":m["lon"],
                "Datetime":dt,"AQI":aqi,
                "PM2.5":max(5, int(aqi*.40+np.random.normal(0,5))),
                "PM10": max(10,int(aqi*.65+np.random.normal(0,8))),
                "NO2":  max(5, int(aqi*.25+np.random.normal(0,4))),
                "SO2":  max(2, int(aqi*.09+np.random.normal(0,2))),
                "CO":   max(1, int(aqi*.05+np.random.normal(0,1))),
                "O3":   max(3, int(aqi*.12+np.random.normal(0,3))),
            })
    df = pd.DataFrame(rows)
    df["Date"]    = df["Datetime"].dt.date
    df["Hour"]    = df["Datetime"].dt.hour
    df["Week"]    = df["Datetime"].dt.isocalendar().week.astype(int)
    df["Weekday"] = df["Datetime"].dt.day_name()
    df["Month"]   = df["Datetime"].dt.strftime("%b %Y")
    return df

df_all = generate_data()

# ── India dot grid (cached) ─────────────────────────────────────────────
@st.cache_data
def build_india_grid(spacing: float = 0.30):
    poly = make_valid(Polygon(INDIA_BOUNDARY))
    pts = []
    for lon in np.arange(67.0, 97.8, spacing):
        for lat in np.arange(7.5, 37.5, spacing):
            if poly.contains(Point(lon, lat)):
                pts.append((lat, lon))
    return pd.DataFrame(pts, columns=["lat","lon"])

@st.cache_data
def interpolate_aqi(grid_key: str, city_aqis_tuple: tuple):
    """
    grid_key is the spacing value as str (for cache invalidation).
    city_aqis_tuple is a sorted tuple of (city, aqi) pairs.
    """
    grid = build_india_grid(float(grid_key))
    c_lons = np.array([CITIES[c]["lon"] for c,_ in city_aqis_tuple])
    c_lats = np.array([CITIES[c]["lat"] for c,_ in city_aqis_tuple])
    c_aqis = np.array([float(a)         for _,a in city_aqis_tuple])
    rbf = RBFInterpolator(
        np.column_stack([c_lons, c_lats]), c_aqis,
        kernel="linear", smoothing=30,
    )
    vals = rbf(grid[["lon","lat"]].values)
    grid["AQI"] = np.clip(vals, 30, 360).round(0).astype(int)
    return grid

# ── Sidebar ─────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("""
    <div style='text-align:center;padding:14px 0 18px'>
      <div style='font-family:Space Mono,monospace;font-size:1rem;
          background:linear-gradient(90deg,#c8f75e,#22d3ee);
          -webkit-background-clip:text;-webkit-text-fill-color:transparent;
          font-weight:700;letter-spacing:1px;'>🌿 AQI India</div>
      <div style='font-size:.65rem;color:#374151;margin-top:3px;'>Intelligence Dashboard</div>
    </div>""", unsafe_allow_html=True)

    st.markdown("##### 🏙 Cities")
    all_cities = sorted(df_all["City"].unique())
    sel_cities = st.multiselect("Cities", all_cities,
        default=["Delhi","Mumbai","Bengaluru","Kolkata","Chennai"],
        label_visibility="collapsed")
    if not sel_cities: sel_cities = all_cities

    st.markdown("---")
    st.markdown("##### 📅 Date Range")
    dmin, dmax = df_all["Date"].min(), df_all["Date"].max()
    d0 = st.date_input("From", value=dmin, min_value=dmin, max_value=dmax)
    d1 = st.date_input("To",   value=dmax, min_value=dmin, max_value=dmax)

    st.markdown("---")
    st.markdown("##### ⏱ Time View")
    view = st.radio("View", ["Hourly","Daily","Weekly","Monthly"],
                    index=1, label_visibility="collapsed")

    st.markdown("---")
    st.markdown("##### 🧪 Pollutant")
    poll = st.selectbox("Pollutant",["AQI","PM2.5","PM10","NO2","SO2","CO","O3"],
                        label_visibility="collapsed")

    st.markdown("---")
    st.markdown("##### 🗺 Dot Map")
    dot_spacing = st.select_slider(
        "Grid spacing (°)", options=[0.20,0.25,0.30,0.35,0.40],
        value=0.30, label_visibility="collapsed",
        help="0.20 = densest (~8000 dots) | 0.40 = fastest")
    dot_size = st.slider("Dot size (px)", 3, 10, 5,
                         label_visibility="collapsed")

# ── Filter ──────────────────────────────────────────────────────────────
df = df_all[
    df_all["City"].isin(sel_cities) &
    (df_all["Date"] >= d0) &
    (df_all["Date"] <= d1)
].copy()
if df.empty:
    st.warning("No data — please widen your selection."); st.stop()

# ── Header ──────────────────────────────────────────────────────────────
avg_nat = int(df["AQI"].mean())
cat, ccol = aqi_cat(avg_nat)
st.markdown(f"""
<div class="header">
  <div style="display:flex;justify-content:space-between;align-items:flex-start;flex-wrap:wrap;gap:10px;">
    <div>
      <div class="htitle">India AQI Intelligence</div>
      <div class="hsub">{len(sel_cities)} cities · {d0.strftime('%d %b')} – {d1.strftime('%d %b %Y')}</div>
    </div>
    <div style="display:flex;align-items:center;gap:10px;flex-wrap:wrap;">
      <span class="badge"><span class="dot"></span> LIVE SIM</span>
      <span style="background:{ccol}22;border:1px solid {ccol}55;padding:5px 14px;
                   border-radius:20px;font-family:Space Mono,monospace;font-size:.78rem;
                   color:{ccol};font-weight:700;">National · {avg_nat} AQI · {cat}</span>
    </div>
  </div>
</div>""", unsafe_allow_html=True)

# ── KPIs ────────────────────────────────────────────────────────────────
city_avg = df.groupby("City")[poll].mean()
worst, best = city_avg.idxmax(), city_avg.idxmin()
avg_v=int(df[poll].mean()); max_v=int(df[poll].max())
_,kcol = aqi_cat(avg_v) if poll=="AQI" else ("","#c8f75e")

def kpi(col, label, val, sub, accent="#c8f75e"):
    col.markdown(f"""<div class="kpi">
      <div class="kpi-label">{label}</div>
      <div class="kpi-val" style="color:{accent};">{val}</div>
      <div class="kpi-sub">{sub}</div></div>""", unsafe_allow_html=True)

k = st.columns(6)
kpi(k[0],f"Avg {poll}",avg_v,f"{len(sel_cities)} cities",kcol)
kpi(k[1],f"Peak {poll}",max_v,"Maximum recorded","#ff4757")
kpi(k[2],"Cleanest",best,f"{int(city_avg[best])} avg","#2ed573")
kpi(k[3],"Worst",worst,f"{int(city_avg[worst])} avg","#ff6b35")
kpi(k[4],"Readings",f"{len(df):,}","3-hr intervals","#22d3ee")
kpi(k[5],"Regions",df["Region"].nunique(),"covered","#e879f9")

# ══════════════════════════════════════════════════════════════════════════
#  INDIA DOT-DENSITY MAP  —  exact India shape filled with uniform dot grid
#  Each dot coloured by AQI interpolated from 20-city anchors via RBF
# ══════════════════════════════════════════════════════════════════════════
st.markdown('<div class="sec">🗺 India AQI · Dot Density Map</div>', unsafe_allow_html=True)

# Build per-city current AQI (all cities, not just selected)
city_aqi_now = {
    city: float(df_all[df_all["City"]==city]["AQI"]
                .loc[df_all["Date"].between(d0,d1)].mean()
                if not df_all[df_all["City"]==city].empty
                else float(CITIES[city]["base"]))
    for city in CITIES
}
# stable cache key
city_aqis_tuple = tuple(sorted(city_aqi_now.items()))
grid = interpolate_aqi(str(dot_spacing), city_aqis_tuple)

col_map, col_legend = st.columns([3,1])

with col_map:
    fig_dot = go.Figure()

    # ① The dot-density map — India filled with coloured uniform dots
    fig_dot.add_trace(go.Scattergl(
        x=grid["lon"], y=grid["lat"],
        mode="markers",
        marker=dict(
            size=dot_size,
            color=grid["AQI"],
            colorscale=AQI_CSCALE,
            cmin=40, cmax=320,
            opacity=0.92,
            line=dict(width=0),
            colorbar=dict(
                title=dict(text="AQI",font=dict(color="#9ca3af",size=11)),
                tickfont=dict(color="#9ca3af",size=9),
                thickness=11, len=0.82, x=1.01,
                bgcolor="rgba(0,0,0,0)",
                bordercolor="#1c2030", borderwidth=1,
                tickvals=[50,100,150,200,300],
                ticktext=["Good","Moderate","Unhealthy*","Unhealthy","V.Unhealthy"],
            ),
            showscale=True,
        ),
        hovertemplate=(
            "Lat %{y:.2f}°N  Lon %{x:.2f}°E<br>"
            "Interpolated AQI: <b>%{marker.color:.0f}</b><br>"
            "<extra></extra>"
        ),
        name="AQI Grid",
    ))

    # ② City markers (selected cities — glowing dot + label)
    sel_df = pd.DataFrame([
        {"City":c,"lat":CITIES[c]["lat"],"lon":CITIES[c]["lon"],
         "AQI":int(city_aqi_now[c])}
        for c in sel_cities
    ])
    sel_colors = [aqi_cat(a)[1] for a in sel_df["AQI"]]

    fig_dot.add_trace(go.Scattergl(
        x=sel_df["lon"], y=sel_df["lat"],
        mode="markers+text",
        text=sel_df["City"],
        textposition="top center",
        textfont=dict(size=9.5,color="#f0f2f5",family="DM Sans"),
        marker=dict(
            size=13, color=sel_colors, opacity=1.0,
            line=dict(width=2,color="rgba(255,255,255,0.6)"), symbol="circle",
        ),
        customdata=sel_df[["AQI","City"]].values,
        hovertemplate=(
            "<b>%{customdata[1]}</b><br>"
            "AQI: <b>%{customdata[0]}</b><br>"
            "<extra></extra>"
        ),
        showlegend=False,
    ))

    fig_dot.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="#090c0f",
        height=560,
        margin=dict(l=0,r=65,t=8,b=8),
        xaxis=dict(
            showgrid=False, zeroline=False, showticklabels=False,
            range=[64,100], scaleanchor="y", scaleratio=1.15,
        ),
        yaxis=dict(
            showgrid=False, zeroline=False, showticklabels=False, range=[5,40],
        ),
        showlegend=False, dragmode="pan",
        annotations=[dict(
            text=f"📍 {len(grid):,} dot-grid points · {dot_spacing}° spacing · scroll to zoom",
            x=0.5,y=-0.01,xref="paper",yref="paper",
            showarrow=False,font=dict(size=9,color="#374151"),
        )]
    )
    st.markdown('<div class="card" style="padding:12px;">', unsafe_allow_html=True)
    st.plotly_chart(fig_dot, use_container_width=True,
                    config={"displayModeBar":True,
                            "modeBarButtonsToRemove":["select2d","lasso2d"],
                            "scrollZoom":True})
    st.markdown('</div>', unsafe_allow_html=True)

with col_legend:
    st.markdown('<div style="height:10px"></div>', unsafe_allow_html=True)
    for label, lo, hi, col_ in [
        ("Good",       0,  50, "#2ed573"),
        ("Moderate",  51, 100, "#c8f75e"),
        ("Unhealthy*",101,150, "#ff8c00"),
        ("Unhealthy", 151,200, "#ff4757"),
        ("V.Unhealthy",201,300,"#c44dff"),
        ("Hazardous", 301,500, "#7f1d1d"),
    ]:
        st.markdown(f"""
        <div style="display:flex;align-items:center;gap:8px;margin-bottom:9px;">
          <div style="width:11px;height:11px;border-radius:50%;background:{col_};flex-shrink:0;"></div>
          <div style="font-size:.74rem;color:#9ca3af;">{label}</div>
          <div style="font-size:.67rem;color:#4b5563;margin-left:auto;">{lo}–{hi if hi<500 else '500+'}</div>
        </div>""", unsafe_allow_html=True)

    st.markdown('<div style="height:14px"></div>', unsafe_allow_html=True)
    st.markdown('<div style="font-family:Space Mono,monospace;font-size:.63rem;'
                'text-transform:uppercase;letter-spacing:1px;color:#4b5563;'
                'margin-bottom:8px;">Selected Cities</div>', unsafe_allow_html=True)
    for city in sorted(sel_cities):
        a = int(city_aqi_now[city]); _, ch = aqi_cat(a)
        st.markdown(f"""
        <div style="display:flex;align-items:center;justify-content:space-between;
                    padding:7px 10px;margin-bottom:5px;border-radius:8px;
                    background:#111318;border:1px solid #1c2030;">
          <div style="font-size:.77rem;color:#d1d5db;">{city}</div>
          <div style="font-size:.77rem;font-weight:700;font-family:Space Mono,monospace;
                      color:{ch};">{a}</div>
        </div>""", unsafe_allow_html=True)

# ── Trend + Pie ─────────────────────────────────────────────────────────
st.markdown(f'<div class="sec">📈 {view} Trend · {poll}</div>', unsafe_allow_html=True)
col_line, col_pie = st.columns([3,2])

with col_line:
    if view=="Hourly":
        tdf = df.groupby(["City","Hour"])[poll].mean().reset_index().rename(columns={"Hour":"x"})
        xtitle="Hour of Day"
    elif view=="Daily":
        df["_ds"]=df["Date"].astype(str)
        tdf = df.groupby(["City","_ds"])[poll].mean().reset_index().rename(columns={"_ds":"x"})
        xtitle="Date"
    elif view=="Weekly":
        tdf = df.groupby(["City","Week"])[poll].mean().reset_index().rename(columns={"Week":"x"})
        xtitle="Week"
    else:
        tdf = df.groupby(["City","Month"])[poll].mean().reset_index().rename(columns={"Month":"x"})
        xtitle="Month"

    fig_line = go.Figure()
    for i,city in enumerate(sel_cities):
        cdf = tdf[tdf["City"]==city]
        fig_line.add_trace(go.Scatter(
            x=cdf["x"], y=cdf[poll], name=city,
            mode="lines+markers",
            line=dict(color=PALETTE[i%len(PALETTE)],width=2.5),
            marker=dict(size=4),
            fill="tozeroy" if len(sel_cities)==1 else None,
            fillcolor=hex_to_rgba(PALETTE[i%len(PALETTE)], 0.1) if len(sel_cities)==1 else None,
            hovertemplate=f"<b>{city}</b><br>{poll}: %{{y:.0f}}<extra></extra>",
        ))
    if poll=="AQI":
        for lv,lc,ln in [(50,"#2ed573","Good"),(100,"#ffd32a","Moderate"),
                         (150,"#ff8c00","Unhealthy*"),(200,"#ff4757","Unhealthy"),
                         (300,"#c44dff","V.Unhealthy")]:
            fig_line.add_hline(y=lv,line_dash="dot",line_color=hex_to_rgba(lc, 0.33),
                               annotation_text=ln,annotation_font_color=lc,
                               annotation_font_size=9)
    theme(fig_line,340)
    fig_line.update_layout(
        title=dict(text=f"{poll} · {view} Trend",font=dict(size=11,color="#6b7280")),
        xaxis_title=xtitle, hovermode="x unified",
        legend=dict(orientation="h",y=1.1,font=dict(size=10)),
    )
    st.markdown('<div class="card">', unsafe_allow_html=True)
    st.plotly_chart(fig_line,use_container_width=True)
    st.markdown('</div>', unsafe_allow_html=True)

with col_pie:
    polls_l = ["PM2.5","PM10","NO2","SO2","CO","O3"]
    pavg = df[polls_l].mean()
    fig_pie = go.Figure(go.Pie(
        labels=pavg.index, values=pavg.round(1), hole=0.55,
        marker=dict(
            colors=["#c8f75e","#22d3ee","#e879f9","#ff6b35","#ffd32a","#a78bfa"],
            line=dict(color="#0b0c10",width=2),
        ),
        textfont=dict(size=10,color="#f0f2f5"),
        hovertemplate="<b>%{label}</b><br>%{value:.1f} avg · %{percent}<extra></extra>",
    ))
    fig_pie.add_annotation(
        text=f"<b>{int(df['AQI'].mean())}</b><br><span style='font-size:9px'>AVG AQI</span>",
        x=0.5,y=0.5,xref="paper",yref="paper",
        showarrow=False,font=dict(size=17,color="#f0f2f5",family="Space Mono"),align="center",
    )
    theme(fig_pie,340)
    fig_pie.update_layout(
        title=dict(text="Pollutant Share",font=dict(size=11,color="#6b7280")),
        legend=dict(font=dict(size=9)),
    )
    st.markdown('<div class="card">', unsafe_allow_html=True)
    st.plotly_chart(fig_pie,use_container_width=True)
    st.markdown('</div>', unsafe_allow_html=True)

# ── Bar + Heatmap ────────────────────────────────────────────────────────
st.markdown('<div class="sec">📊 City Comparison · Heatmap</div>', unsafe_allow_html=True)
col_bar, col_heat = st.columns([2,3])

with col_bar:
    bdf = df.groupby("City")[poll].mean().reset_index().sort_values(poll)
    bdf["Col"] = bdf[poll].apply(lambda x: aqi_cat(x)[1] if poll=="AQI" else "#c8f75e")
    fig_bar = go.Figure(go.Bar(
        x=bdf[poll], y=bdf["City"], orientation="h",
        marker=dict(color=list(bdf["Col"]),line=dict(width=0)),
        text=bdf[poll].astype(int), textposition="outside",
        textfont=dict(size=9,color="#9ca3af"),
        hovertemplate="<b>%{y}</b><br>"+poll+": %{x:.0f}<extra></extra>",
    ))
    theme(fig_bar,380)
    fig_bar.update_layout(
        title=dict(text=f"Avg {poll} by City",font=dict(size=11,color="#6b7280")),
        bargap=0.28,
    )
    st.markdown('<div class="card">', unsafe_allow_html=True)
    st.plotly_chart(fig_bar,use_container_width=True)
    st.markdown('</div>', unsafe_allow_html=True)

with col_heat:
    hdf = df.groupby(["Weekday","Hour"])[poll].mean().reset_index()
    day_ord = ["Monday","Tuesday","Wednesday","Thursday","Friday","Saturday","Sunday"]
    pivot = hdf.pivot_table(values=poll,index="Weekday",columns="Hour")
    pivot = pivot.reindex([d for d in day_ord if d in pivot.index])
    fig_heat = go.Figure(go.Heatmap(
        z=pivot.values,
        x=[f"{h:02d}:00" for h in pivot.columns],
        y=pivot.index.tolist(),
        colorscale=AQI_CSCALE,
        hovertemplate="<b>%{y} %{x}</b><br>"+poll+": %{z:.0f}<extra></extra>",
        colorbar=dict(
            title=dict(text=poll,font=dict(color="#9ca3af",size=10)),
            tickfont=dict(color="#9ca3af",size=9),
            thickness=10,len=0.8,bgcolor="rgba(0,0,0,0)",
        ),
    ))
    theme(fig_heat,380)
    fig_heat.update_layout(
        title=dict(text=f"{poll} · Hour × Day Heatmap",font=dict(size=11,color="#6b7280")),
        xaxis=dict(tickangle=-45,tickfont=dict(size=7)),
    )
    st.markdown('<div class="card">', unsafe_allow_html=True)
    st.plotly_chart(fig_heat,use_container_width=True)
    st.markdown('</div>', unsafe_allow_html=True)

# ── Radar + Violin ───────────────────────────────────────────────────────
st.markdown('<div class="sec">🔬 Pollutant Profile · Distribution</div>', unsafe_allow_html=True)
col_r, col_v = st.columns(2)

with col_r:
    radar_df = df.groupby("City")[["PM2.5","PM10","NO2","SO2","CO","O3"]].mean()
    rcats=["PM2.5","PM10","NO2","SO2","CO","O3"]; maxs=[150,250,100,40,20,80]
    fig_r = go.Figure()
    for i,city in enumerate(sel_cities[:8]):
        if city not in radar_df.index: continue
        raw = radar_df.loc[city,rcats].tolist()
        norm = [min(100,v/m*100) for v,m in zip(raw,maxs)]+[min(100,raw[0]/maxs[0]*100)]
        fig_r.add_trace(go.Scatterpolar(
            r=norm, theta=rcats+[rcats[0]], name=city,
            line=dict(color=PALETTE[i%len(PALETTE)],width=2),
            fill="toself",fillcolor=hex_to_rgba(PALETTE[i%len(PALETTE)], 0.09),
        ))
    theme(fig_r,360)
    fig_r.update_layout(
        title=dict(text="Pollutant Radar (normalised)",font=dict(size=11,color="#6b7280")),
        polar=dict(
            bgcolor="rgba(0,0,0,0)",
            radialaxis=dict(visible=True,range=[0,100],tickfont=dict(size=7,color="#4b5563"),
                            gridcolor="#1c2030",linecolor="#1c2030"),
            angularaxis=dict(tickfont=dict(size=9,color="#9ca3af"),gridcolor="#1c2030"),
        ),
        legend=dict(font=dict(size=9),x=1.05),
    )
    st.markdown('<div class="card">', unsafe_allow_html=True)
    st.plotly_chart(fig_r,use_container_width=True)
    st.markdown('</div>', unsafe_allow_html=True)

with col_v:
    fig_v = go.Figure()
    for i,city in enumerate(sel_cities):
        cdata = df[df["City"]==city][poll]
        fig_v.add_trace(go.Violin(
            y=cdata, x=[city]*len(cdata), name=city,
            line_color=PALETTE[i%len(PALETTE)],
            fillcolor=hex_to_rgba(PALETTE[i%len(PALETTE)], 0.14),
            box_visible=True, meanline_visible=True, points=False,
        ))
    if poll=="AQI":
        for lv,lc in [(50,"rgba(46, 213, 115, 0.14)"),(100,"rgba(255, 211, 42, 0.14)"),(200,"rgba(255, 71, 87, 0.14)")]:
            fig_v.add_hrect(y0=0,y1=lv,fillcolor=lc,line_width=0,layer="below")
    theme(fig_v,360)
    fig_v.update_layout(
        title=dict(text=f"{poll} Distribution",font=dict(size=11,color="#6b7280")),
        violinmode="group",showlegend=False,
    )
    st.markdown('<div class="card">', unsafe_allow_html=True)
    st.plotly_chart(fig_v,use_container_width=True)
    st.markdown('</div>', unsafe_allow_html=True)

# ── Monthly + Rolling ────────────────────────────────────────────────────
st.markdown('<div class="sec">📅 Monthly Breakdown · 7-Day Rolling Avg</div>', unsafe_allow_html=True)
col_m, col_roll = st.columns(2)

with col_m:
    mc = df.groupby(["Month","City"])["AQI"].mean().reset_index()
    mord = sorted(df["Month"].unique(),key=lambda x:pd.to_datetime(x,format="%b %Y"))
    fig_m = go.Figure()
    for i,city in enumerate(sel_cities):
        cdf = mc[mc["City"]==city].set_index("Month")
        fig_m.add_trace(go.Bar(
            x=[m for m in mord if m in cdf.index],
            y=[cdf.loc[m,"AQI"] for m in mord if m in cdf.index],
            name=city,marker_color=PALETTE[i%len(PALETTE)],opacity=0.85,
        ))
    theme(fig_m,300)
    fig_m.update_layout(
        title=dict(text="Monthly Avg AQI",font=dict(size=11,color="#6b7280")),
        barmode="group",bargap=0.2,
        legend=dict(font=dict(size=9),orientation="h",y=1.1),
    )
    st.markdown('<div class="card">', unsafe_allow_html=True)
    st.plotly_chart(fig_m,use_container_width=True)
    st.markdown('</div>', unsafe_allow_html=True)

with col_roll:
    fig_roll = go.Figure()
    for i,city in enumerate(sel_cities):
        rdf = (df[df["City"]==city].groupby("Date")[poll].mean()
               .reset_index().sort_values("Date"))
        rdf["roll"] = rdf[poll].rolling(7,min_periods=1).mean()
        fig_roll.add_trace(go.Scatter(
            x=rdf["Date"].astype(str),y=rdf[poll],
            line=dict(color=hex_to_rgba(PALETTE[i%len(PALETTE)], 0.27),width=1,dash="dot"),
            showlegend=False,hoverinfo="skip",
        ))
        fig_roll.add_trace(go.Scatter(
            x=rdf["Date"].astype(str),y=rdf["roll"],name=city,
            line=dict(color=PALETTE[i%len(PALETTE)],width=2.5),
            hovertemplate=f"<b>{city}</b><br>{poll}: %{{y:.0f}}<extra></extra>",
        ))
    theme(fig_roll,300)
    fig_roll.update_layout(
        title=dict(text=f"7-Day Rolling Avg · {poll}",font=dict(size=11,color="#6b7280")),
        hovermode="x unified",
        legend=dict(orientation="h",y=1.1,font=dict(size=9)),
    )
    st.markdown('<div class="card">', unsafe_allow_html=True)
    st.plotly_chart(fig_roll,use_container_width=True)
    st.markdown('</div>', unsafe_allow_html=True)

# ── Summary table ────────────────────────────────────────────────────────
st.markdown('<div class="sec">📋 City Summary Table</div>', unsafe_allow_html=True)
summ = df.groupby("City").agg(
    Avg_AQI=("AQI","mean"),Max_AQI=("AQI","max"),Min_AQI=("AQI","min"),
    PM25=("PM2.5","mean"),PM10=("PM10","mean"),NO2=("NO2","mean"),
    Region=("Region","first"),
).reset_index()
summ["Status"] = summ["Avg_AQI"].apply(lambda x: aqi_cat(int(x))[0])
summ["Avg_AQI"] = summ["Avg_AQI"].round(0).astype(int)
summ = summ.sort_values("Avg_AQI",ascending=False)
st.markdown('<div class="card">', unsafe_allow_html=True)
st.dataframe(
    summ[["City","Region","Avg_AQI","Max_AQI","Min_AQI","PM25","PM10","NO2","Status"]]
    .style.background_gradient(subset=["Avg_AQI"],cmap="RdYlGn_r")
    .format({"PM25":"{:.0f}","PM10":"{:.0f}","NO2":"{:.0f}"})
    .set_properties(**{"background-color":"#111318","color":"#f0f2f5","border-color":"#1c2030"}),
    use_container_width=True, height=320,
)
st.markdown('</div>', unsafe_allow_html=True)

# ── Footer ───────────────────────────────────────────────────────────────
st.markdown("""
<div style="text-align:center;padding:24px 0 8px;color:#374151;font-size:.67rem;
            font-family:Space Mono,monospace;border-top:1px solid #1c2030;margin-top:16px;">
  🌿 India AQI Intelligence Dashboard · Dot grid via Shapely polygon + RBF spatial interpolation ·
  Connect OpenAQ API for live data · Built with Streamlit + Plotly
</div>""", unsafe_allow_html=True)
