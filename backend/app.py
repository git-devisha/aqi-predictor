import os
import time
import requests
import numpy as np
import pandas as pd
import streamlit as st
import plotly.express as px
import pydeck as pdk
from datetime import datetime, timedelta
from dotenv import load_dotenv

# ================== ENV & CONFIG ==================
load_dotenv()
API_KEY = os.getenv("OPENWEATHER_API_KEY")

if not API_KEY:
    st.error("OpenWeather API key not found. Add it to .env file.")
    st.stop()

st.set_page_config(
    page_title="AQI Forecast Command Center",
    layout="wide",
    page_icon="🌍"
)

# ================== UTIL FUNCTIONS ==================
def get_geo_info(query, limit=5):
    url = "http://api.openweathermap.org/geo/1.0/direct"
    params = {"q": query, "limit": limit, "appid": API_KEY}
    return requests.get(url, params=params).json()


def get_current_aqi(lat, lon):
    url = "http://api.openweathermap.org/data/2.5/air_pollution"
    params = {"lat": lat, "lon": lon, "appid": API_KEY}
    return requests.get(url, params=params).json()


def get_historical_aqi(lat, lon, hours=72):
    """
    Fetch historical AQI (last N hours) using OpenWeather history endpoint
    """
    end = int(time.time())
    start = end - hours * 3600

    url = "http://api.openweathermap.org/data/2.5/air_pollution/history"
    params = {
        "lat": lat,
        "lon": lon,
        "start": start,
        "end": end,
        "appid": API_KEY
    }

    data = requests.get(url, params=params).json()
    records = []

    for item in data.get("list", []):
        records.append({
            "time": datetime.fromtimestamp(item["dt"]),
            "aqi": item["main"]["aqi"],
            "pm2_5": item["components"]["pm2_5"]
        })

    return pd.DataFrame(records)


def aqi_category(idx):
    mapping = {
        1: ("Good", "#00e400"),
        2: ("Fair", "#ffff00"),
        3: ("Moderate", "#ff7e00"),
        4: ("Poor", "#ff0000"),
        5: ("Very Poor", "#8f3f97")
    }
    return mapping.get(idx, ("Unknown", "#ffffff"))


def forecast_aqi(history_df, horizon=24):
    """
    Simple but real forecast:
    Rolling mean + trend extrapolation
    """
    history_df = history_df.sort_values("time")
    pm_series = history_df["pm2_5"]

    trend = np.polyfit(range(len(pm_series)), pm_series, 1)[0]
    base = pm_series.rolling(6).mean().iloc[-1]

    forecast = [
        max(base + trend * i, 0)
        for i in range(1, horizon + 1)
    ]

    times = pd.date_range(datetime.now(), periods=horizon, freq="h")
    return pd.DataFrame({"time": times, "pm2_5": forecast})


# ================== UI ==================
st.title("🌍 AQI Forecast Command Center")
st.markdown("---")

# ---------- Sidebar ----------
st.sidebar.header("📍 Location Search")
query = st.sidebar.text_input("Enter city name", "New Delhi")

if len(query) < 3:
    st.sidebar.info("Type at least 3 characters")
    st.stop()

locations = get_geo_info(query)

if not locations or not isinstance(locations[0], dict):
    st.sidebar.error("No locations found.")
    st.stop()

labels = [
    f"{l['name']}, {l.get('state','')}, {l['country']}".strip(", ")
    for l in locations
]

choice = st.sidebar.selectbox("Select location", labels)
loc = locations[labels.index(choice)]

lat, lon = loc["lat"], loc["lon"]

# ---------- Data ----------
current = get_current_aqi(lat, lon)
current_data = current["list"][0]

aqi_idx = current_data["main"]["aqi"]
pollutants = current_data["components"]
aqi_name, aqi_color = aqi_category(aqi_idx)

history_df = get_historical_aqi(lat, lon, hours=72)
forecast_df = forecast_aqi(history_df)

# ---------- Metrics ----------
m1, m2, m3, m4 = st.columns(4)
m1.metric("AQI Index", aqi_idx, aqi_name)
m2.metric("PM2.5", f"{pollutants['pm2_5']} µg/m³")
m3.metric("PM10", f"{pollutants['pm10']} µg/m³")
m4.metric("O₃", f"{pollutants['o3']} µg/m³")

# ---------- Layout ----------
left, right = st.columns([1.2, 1], gap="large")

# ===== LEFT: GRAPH =====
with left:
    st.subheader("📈 AQI Forecast (Next 24 Hours)")

    plot_df = forecast_df.copy()
    fig = px.line(
        plot_df,
        x="time",
        y="pm2_5",
        labels={"pm2_5": "PM2.5 (µg/m³)", "time": "Time"},
        template="plotly_dark"
    )
    fig.update_traces(line_color=aqi_color)
    st.plotly_chart(fig, use_container_width=True)

    st.subheader("🧪 Current Pollutant Breakdown")
    pol_df = pd.DataFrame(pollutants.items(), columns=["Pollutant", "Value"])
    st.bar_chart(pol_df.set_index("Pollutant"))

# ===== RIGHT: MAP =====
with right:
    st.subheader("🗺️ AQI Map View")

    map_df = pd.DataFrame([{
        "lat": lat,
        "lon": lon,
        "location": choice,
        "aqi": aqi_idx,
        "category": aqi_name,
        "pm25": pollutants["pm2_5"]
    }])

    layer = pdk.Layer(
        "ScatterplotLayer",
        map_df,
        get_position=["lon", "lat"],
        get_radius=600,
        get_fill_color=[
            255 if aqi_idx >= 4 else 0,
            165 if aqi_idx == 3 else 200,
            0
        ],
        pickable=True
    )

    view = pdk.ViewState(latitude=lat, longitude=lon, zoom=11, pitch=40)

    tooltip = {
        "html": """
        <b>{location}</b><br/>
        AQI: <b>{aqi}</b><br/>
        Category: {category}<br/>
        PM2.5: {pm25} µg/m³
        """,
        "style": {"backgroundColor": "black", "color": "white"}
    }

    st.pydeck_chart(pdk.Deck(
        map_style="mapbox://styles/mapbox/dark-v10",
        initial_view_state=view,
        layers=[layer],
        tooltip=tooltip
    ))

    st.success("Live AQI + historical forecast loaded successfully.")
