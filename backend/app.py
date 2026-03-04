import streamlit as st
from streamlit_js_eval import get_geolocation
from grpc_client import get_grpc_prediction
import plotly.express as px
import pandas as pd

st.set_page_config(page_title="Google AQI Center", layout="wide")
st.title("📍 Location-Aware AQI Predictor")

# Real-time Location Access
location = get_geolocation()

with st.sidebar:
    st.header("Settings")
    use_manual = st.checkbox("Manual Overrides")
    lat_m = st.number_input("Lat", value=28.6139) if use_manual else None
    lon_m = st.number_input("Lon", value=77.2090) if use_manual else None

final_lat, final_lon = None, None
if use_manual:
    final_lat, final_lon = lat_m, lon_m
elif location:
    final_lat, final_lon = location['coords']['latitude'], location['coords']['longitude']
    st.success(f"GPS Connected: {final_lat:.4f}, {final_lon:.4f}")

if final_lat and st.button("Generate Forecast"):
    response = get_grpc_prediction(final_lat, final_lon)
    if response:
        st.metric("System Status", response.status)
        st.subheader(f"Results: {response.location_name}")
        st.info(f"**AI Insight:** {response.reasoning}")
        
        # FIX: Explicit list conversion for Plotly serialization
        df = pd.DataFrame({"Hour": range(1, 25), "AQI": list(response.forecast)})
        fig = px.line(df, x="Hour", y="AQI", title="24-Hour Predictive Trend", markers=True)
        st.plotly_chart(fig, use_container_width=True)