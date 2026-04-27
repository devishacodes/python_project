import streamlit as st
import pandas as pd
import numpy as np
from sklearn.linear_model import LinearRegression
import plotly.graph_objects as go
import plotly.express as px

# Page config
st.set_page_config(layout="wide", page_title="Air Quality Index", initial_sidebar_state="collapsed")

# Load data
df = pd.read_csv("aqi_data.csv")

# CSS Styling
st.markdown("""
<style>
    [data-testid="stMetricValue"] {
        font-size: 2.5rem;
    }
    .pollutant-card {
        padding: 20px;
        border-radius: 12px;
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
        text-align: center;
        box-shadow: 0 4px 15px rgba(0,0,0,0.1);
    }
    .summary-card {
        padding: 15px;
        border-radius: 12px;
        background-color: #f8f9fa;
        border-left: 4px solid #667eea;
    }
</style>
""", unsafe_allow_html=True)

# AQI Category Function
def aqi_category(aqi):
    if aqi <= 50:
        return "Good", "#00C751"
    elif aqi <= 100:
        return "Satisfactory", "#FFB81C"
    elif aqi <= 200:
        return "Moderate", "#FF6B35"
    elif aqi <= 300:
        return "Poor", "#E63946"
    else:
        return "Severe", "#8B0000"

# ============================================================
# HEADER
# ============================================================
st.markdown("# 🌍 Air Quality Intelligence Hub")
st.markdown("---")

# ============================================================
# SIDEBAR - LEFT PANEL
# ============================================================
with st.sidebar:
    st.subheader("What's Air Improvement?")
    st.info("By Air Improvement, Economic Growth Rates Are Improved Because Cleaner Air Means Lower Air-Pollution-Related Illnesses, Which In Turn Means Less Money Spent On Medical Treatments And Lower Absenteeism Among American Workers.")
    
    st.subheader("📊 Store")
    col1, col2 = st.columns(2)
    with col1:
        st.image("https://via.placeholder.com/100", caption="SEF-9")
    with col2:
        st.image("https://via.placeholder.com/100", caption="BWEY")
    
    st.subheader("💬 Forums")
    st.markdown("[Join New Forum](#)")

# ============================================================
# MAIN LAYOUT - 3 COLUMNS
# ============================================================
left_col, center_col, right_col = st.columns([1, 2, 1.2], gap="large")

# ============================================================
# LEFT COLUMN - CITY & AREA SELECTION
# ============================================================
with left_col:
    st.subheader("📍 Select Location")
    city = st.selectbox("City", df['City'].unique(), key="city_select")
    city_data = df[df['City'] == city]
    
    area = st.selectbox("Area", city_data['Location'].unique(), key="area_select")
    area_data = city_data[city_data['Location'] == area]
    
    # Get latest data
    latest_record = area_data.iloc[-1]
    latest_aqi = latest_record['AQI']
    category, color = aqi_category(latest_aqi)
    
    st.markdown("---")
    st.markdown("### 📊 Current Metrics")
    
    col1, col2 = st.columns(2)
    with col1:
        st.metric("PM2.5", f"{latest_record['PM2.5']} μg/m³")
    with col2:
        st.metric("PM10", f"{latest_record['PM10']} μg/m³")
    
    col1, col2 = st.columns(2)
    with col1:
        st.metric("NO2", f"{latest_record['NO2']} μg/m³")
    with col2:
        st.metric("SO2", f"{latest_record['SO2']} μg/m³")

# ============================================================
# CENTER COLUMN - POLLUTANTS & WORLD REPORTS
# ============================================================
with center_col:
    # Pollutants Section
    st.subheader("💨 Pollutants (Today's Data)")
    
    pollutants_col1, pollutants_col2, pollutants_col3 = st.columns(3, gap="medium")
    
    with pollutants_col1:
        so2_val = latest_record['SO2']
        st.markdown(f"""
        <div class="pollutant-card">
            <h3>SO2</h3>
            <h1>{so2_val} μg/m³</h1>
            <p>Sulfur Dioxide</p>
        </div>
        """, unsafe_allow_html=True)
    
    with pollutants_col2:
        pm_val = latest_record['PM2.5']
        st.markdown(f"""
        <div class="pollutant-card">
            <h3>PM</h3>
            <h1>{pm_val} μg/m³</h1>
            <p>Particulate Matter</p>
        </div>
        """, unsafe_allow_html=True)
    
    with pollutants_col3:
        co_val = latest_record['NO2']
        st.markdown(f"""
        <div class="pollutant-card">
            <h3>CO</h3>
            <h1>{co_val} μg/m³</h1>
            <p>Carbon Monoxide</p>
        </div>
        """, unsafe_allow_html=True)
    
    st.markdown("---")
    
    # World Reports Section
    st.subheader("🌍 World Reports")
    
    world_col1, world_col2, world_col3 = st.columns(3, gap="medium")
    
    with world_col1:
        st.markdown("""
        <div class="summary-card">
            <h4>🇱🇻 Latvia</h4>
            <p><strong>AQI: 8</strong></p>
            <p style="color: #666; font-size: 0.9em;">Best AQI</p>
        </div>
        """, unsafe_allow_html=True)
    
    with world_col2:
        st.markdown("""
        <div class="summary-card">
            <h4>New York</h4>
            <p><strong>Your Location</strong></p>
            <p style="color: #666; font-size: 0.9em;">Current Monitoring</p>
        </div>
        """, unsafe_allow_html=True)
    
    with world_col3:
        st.markdown("""
        <div class="summary-card">
            <h4>🇹🇷 Turkey</h4>
            <p><strong>AQI: 194</strong></p>
            <p style="color: #666; font-size: 0.9em;">Worst AQI</p>
        </div>
        """, unsafe_allow_html=True)
    
    st.markdown("---")
    
    # Weather Section
    st.subheader("🌤️ Weather")
    
    weather_col1, weather_col2, weather_col3 = st.columns(3, gap="medium")
    
    with weather_col1:
        st.markdown("""
        <div class="summary-card">
            <h4>Wind Speed</h4>
            <p><strong>12 km/h</strong></p>
            <p style="color: #666; font-size: 0.9em;">Moderate</p>
        </div>
        """, unsafe_allow_html=True)
    
    with weather_col2:
        st.markdown("""
        <div class="summary-card">
            <h4>Temperature</h4>
            <p><strong>29°C</strong></p>
            <p style="color: #666; font-size: 0.9em;">Feels Like</p>
        </div>
        """, unsafe_allow_html=True)
    
    with weather_col3:
        st.markdown("""
        <div class="summary-card">
            <h4>Humidity</h4>
            <p><strong>65%</strong></p>
            <p style="color: #666; font-size: 0.9em;">Moderate</p>
        </div>
        """, unsafe_allow_html=True)


# ============================================================
# RIGHT COLUMN - SUMMARY & ANALYSIS
# ============================================================
with right_col:
    st.subheader("📈 Summary")
    
    # Quality Index
    st.markdown(f"""
    <div class="summary-card">
        <h3 style="color: {color};">{latest_aqi}</h3>
        <p><strong>AQI</strong></p>
        <p style="color: {color}; font-size: 1.1em; font-weight: bold;">{category}</p>
    </div>
    """, unsafe_allow_html=True)
    
    st.markdown("---")
    
    # Pollutants Summary
    st.markdown("### 💨 Pollutants")
    
    pollutants_summary = {
        "CO": latest_record['NO2'],
        "SO2": latest_record['SO2'],
        "PM": latest_record['PM2.5']
    }
    
    for pollutant, value in pollutants_summary.items():
        st.markdown(f"""
        <div class="summary-card" style="margin-bottom: 10px;">
            <div style="display: flex; justify-content: space-between;">
                <span>{pollutant}</span>
                <span style="color: #667eea;"><strong>{value} μg/m³</strong></span>
            </div>
        </div>
        """, unsafe_allow_html=True)
    
    st.markdown("---")
    
    # Analysis Section
    st.markdown("### 📊 Analysis")
    
    # Historical trend chart
    area_data_sorted = area_data.sort_values('Date').reset_index(drop=True)
    
    fig = go.Figure()
    fig.add_trace(go.Bar(
        x=list(range(len(area_data_sorted))),
        y=area_data_sorted['AQI'].values,
        marker_color='#667eea',
        name='AQI'
    ))
    fig.update_layout(
        height=300,
        showlegend=False,
        margin=dict(l=0, r=0, t=0, b=0),
        xaxis_title="Days",
        yaxis_title="AQI"
    )
    st.plotly_chart(fig, use_container_width=True)
    
    # AQI Prediction
    st.markdown("---")
    st.markdown("### 🔮 7-Day Forecast")
    
    area_data_sorted['Day'] = np.arange(len(area_data_sorted))
    X = area_data_sorted[['Day']]
    y = area_data_sorted['AQI']
    
    model = LinearRegression()
    model.fit(X, y)
    
    future_days = np.arange(len(area_data_sorted), len(area_data_sorted)+7).reshape(-1,1)
    predictions = model.predict(future_days)
    
    pred_df = pd.DataFrame({
        "Day": range(1, 8),
        "Predicted AQI": predictions
    })
    
    fig_pred = go.Figure()
    fig_pred.add_trace(go.Scatter(
        x=pred_df['Day'],
        y=pred_df['Predicted AQI'],
        mode='lines+markers',
        marker_color='#764ba2',
        name='Forecast'
    ))
    fig_pred.update_layout(
        height=250,
        showlegend=False,
        margin=dict(l=0, r=0, t=0, b=0),
        xaxis_title="Days",
        yaxis_title="AQI"
    )
    st.plotly_chart(fig_pred, use_container_width=True)

# ============================================================
# BOTTOM SECTION - FULL WIDTH
# ============================================================
st.markdown("---")
st.subheader("📍 Map View - City Level")

map_data = city_data[['Location', 'Latitude', 'Longitude']].drop_duplicates()
st.map(map_data.rename(columns={
    "Latitude": "lat",
    "Longitude": "lon"
}))

st.markdown("---")
st.subheader("📋 Detailed Data")
st.dataframe(area_data_sorted, use_container_width=True)
# -------------------------------
# 📈 AQI TREND GRAPH
# -------------------------------

area_data['Date'] = pd.to_datetime(area_data['Date'])

area_data = area_data.sort_values('Date')

st.subheader("📈 AQI Trend Over Time")

st.line_chart(area_data.set_index('Date')['AQI'])
# -------------------------------
# 🏆 TOP AREAS ANALYSIS
# -------------------------------

st.subheader("🏆 Area Rankings")

avg_aqi = city_data.groupby('Location')['AQI'].mean()

top_clean = avg_aqi.nsmallest(5)
top_polluted = avg_aqi.nlargest(5)

st.write("🌿 Top 5 Cleanest Areas")
st.write(top_clean)

st.write("🚨 Top 5 Most Polluted Areas")
st.write(top_polluted)
# -------------------------------
# 🧪 POLLUTANT CONTRIBUTION
# -------------------------------

st.subheader("🧪 Pollutant Contribution")

pollutants = ['PM2.5', 'PM10', 'NO2', 'SO2']

avg_pollution = area_data[pollutants].mean()

st.bar_chart(avg_pollution)
# -------------------------------
# 🧠 HEALTH ADVICE
# -------------------------------

def health_advice(aqi):
    if aqi <= 50:
        return "✅ Air is clean. Safe to go outside."
    elif aqi <= 100:
        return "🙂 Acceptable air quality. Sensitive people take care."
    elif aqi <= 200:
        return "⚠️ Limit outdoor activity."
    elif aqi <= 300:
        return "😷 Wear mask outside."
    else:
        return "🚨 Stay indoors. Avoid outdoor exposure."

st.subheader("🧠 Health Advice")
st.write(health_advice(latest_aqi))
# -------------------------------
# 🌤️ BEST DAY ANALYSIS
# -------------------------------

best_day = area_data.loc[area_data['AQI'].idxmin()]

st.subheader("🌤️ Best Day to Go Outside")
st.write(best_day['Date'])
# -------------------------------
# 📊 FINAL SUMMARY
# -------------------------------

st.subheader("📊 AQI Summary")

col1, col2 = st.columns(2)

with col1:
    st.write("City:", city)
    st.write("Area:", area)

with col2:
    st.write("Current AQI:", latest_aqi)
    st.write("Category:", category)