"""
City Air Quality and Meteorological Trend Explorer.
High-resolution time-series, rolling averages, danger zones, and weather overlays.
"""

import sys
from pathlib import Path

_root = str(Path(__file__).resolve().parent.parent.parent)
if _root not in sys.path:
    sys.path.insert(0, _root)

import streamlit as st
import plotly.graph_objects as go
import pandas as pd

from dashboard.utils import (
    inject_custom_css,
    fetch_hourly_data,
    NAQI_BENCHMARKS,
)
from src.utils.config_loader import load_cities_config

st.set_page_config(page_title="City Trend Explorer", page_icon="📈", layout="wide")
inject_custom_css()

st.title("📈 City Air Quality Trend Explorer")
st.caption("Deep-dive historical analysis, diurnal cycles, 24-hour moving averages, and multi-pollutant profiles.")

cities = [c.name for c in load_cities_config()]
col_sel1, col_sel2 = st.columns([1.5, 2.5])
with col_sel1:
    selected_city = st.selectbox("Select Target City:", cities, index=1 if "Delhi" in cities else 0)

df = fetch_hourly_data(city_name=selected_city)

if df.empty:
    st.warning(
        f"⚠️ No historical hourly records found for {selected_city}. Please run historical backfill (`make backfill`)."
    )
else:
    df["timestamp_ist"] = pd.to_datetime(df["timestamp_ist"])
    min_date = df["timestamp_ist"].min().date()
    max_date = df["timestamp_ist"].max().date()

    with col_sel2:
        date_range = st.date_input("Filter Date Range:", value=(min_date, max_date))

    if isinstance(date_range, tuple) and len(date_range) == 2:
        start_d, end_d = date_range
        mask = (df["timestamp_ist"].dt.date >= start_d) & (df["timestamp_ist"].dt.date <= end_d)
        filtered_df = df[mask].sort_values("timestamp_ist")
    else:
        filtered_df = df.sort_values("timestamp_ist")

    # City Summary Header
    avg_aqi = round(filtered_df["us_aqi"].mean(), 1)
    max_aqi = int(filtered_df["us_aqi"].max())
    min_aqi = int(filtered_df["us_aqi"].min())
    avg_pm25 = round(filtered_df["pm2_5"].mean(), 1)
    avg_pm10 = round(filtered_df["pm10"].mean(), 1)

    s1, s2, s3, s4, s5 = st.columns(5)
    s1.metric("Average AQI", f"{avg_aqi}", delta=f"Min {min_aqi} - Max {max_aqi}")
    s2.metric("Average PM2.5", f"{avg_pm25} µg/m³", delta="Inhalable Fine Dust")
    s3.metric("Average PM10", f"{avg_pm10} µg/m³", delta="Coarse Particles")
    s4.metric("Avg Temperature", f"{round(filtered_df['temperature_2m'].mean(), 1)} °C")
    s5.metric("Avg Humidity", f"{round(filtered_df['relative_humidity_2m'].mean(), 1)} %")

    st.markdown("<br/>", unsafe_allow_html=True)

    # 1. Main Time Series: Raw AQI + 24h Moving Average + Danger Bands
    st.subheader(f"⏱️ Chronological AQI Progression & Moving Average - {selected_city}")

    fig_aqi = go.Figure()

    # Raw hourly trace
    fig_aqi.add_trace(
        go.Scatter(
            x=filtered_df["timestamp_ist"],
            y=filtered_df["us_aqi"],
            mode="lines",
            name="Hourly AQI",
            line=dict(color="rgba(255, 255, 255, 0.45)", width=1.2),
            hoverinfo="x+y",
        )
    )

    # 24h Rolling Trendline
    if "aqi_rolling_24h" in filtered_df.columns:
        fig_aqi.add_trace(
            go.Scatter(
                x=filtered_df["timestamp_ist"],
                y=filtered_df["aqi_rolling_24h"],
                mode="lines",
                name="24h Rolling Mean (Trend)",
                line=dict(color="#00e676", width=3),
            )
        )

    # Colored NAQI Threshold Danger Bands
    for cat, info in NAQI_BENCHMARKS.items():
        r_start, r_end = info["range"]
        fig_aqi.add_hrect(
            y0=r_start,
            y1=min(r_end, 500),
            fillcolor=info["color"],
            opacity=0.10,
            line_width=0,
            annotation_text=f"{cat} ({r_start}-{r_end})",
            annotation_position="top left",
            annotation_font=dict(size=10, color=info["color"]),
        )

    fig_aqi.update_layout(
        height=480,
        margin={"r": 20, "t": 30, "l": 20, "b": 30},
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        xaxis=dict(title="Timestamp (IST)", gridcolor="rgba(255,255,255,0.06)"),
        yaxis=dict(
            title="Air Quality Index (AQI)", gridcolor="rgba(255,255,255,0.06)", range=[0, min(500, max_aqi + 40)]
        ),
        hovermode="x unified",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
    )
    st.plotly_chart(fig_aqi, use_container_width=True)

    # 2. Multi-Pollutant Comparison & Weather Overlay
    c_p1, c_p2 = st.columns(2)

    with c_p1:
        st.subheader("🔬 Fine vs Coarse Particulates (PM2.5 vs PM10)")
        fig_pm = go.Figure()
        fig_pm.add_trace(
            go.Scatter(
                x=filtered_df["timestamp_ist"],
                y=filtered_df["pm2_5"],
                mode="lines",
                name="PM2.5",
                line=dict(color="#ff9100", width=2),
            )
        )
        fig_pm.add_trace(
            go.Scatter(
                x=filtered_df["timestamp_ist"],
                y=filtered_df["pm10"],
                mode="lines",
                name="PM10",
                line=dict(color="#00b0ff", width=2),
            )
        )
        fig_pm.update_layout(
            height=380,
            margin={"r": 10, "t": 30, "l": 10, "b": 20},
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            xaxis=dict(gridcolor="rgba(255,255,255,0.06)"),
            yaxis=dict(title="Concentration (µg/m³)", gridcolor="rgba(255,255,255,0.06)"),
            hovermode="x unified",
            legend=dict(orientation="h", y=1.05),
        )
        st.plotly_chart(fig_pm, use_container_width=True)

    with c_p2:
        st.subheader("🌦️ Meteorological Synchronicity (Temp & Humidity)")
        fig_wx = go.Figure()
        fig_wx.add_trace(
            go.Scatter(
                x=filtered_df["timestamp_ist"],
                y=filtered_df["temperature_2m"],
                name="Temperature (°C)",
                line=dict(color="#ff5252", width=2),
                yaxis="y1",
            )
        )
        fig_wx.add_trace(
            go.Scatter(
                x=filtered_df["timestamp_ist"],
                y=filtered_df["relative_humidity_2m"],
                name="Relative Humidity (%)",
                line=dict(color="#448aff", width=2, dash="dot"),
                yaxis="y2",
            )
        )
        fig_wx.update_layout(
            height=380,
            margin={"r": 20, "t": 30, "l": 10, "b": 20},
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            xaxis=dict(gridcolor="rgba(255,255,255,0.06)"),
            yaxis=dict(title="Temperature (°C)", gridcolor="rgba(255,255,255,0.06)"),
            yaxis2=dict(title="Humidity (%)", overlaying="y", side="right", gridcolor="rgba(255,255,255,0.0)"),
            hovermode="x unified",
            legend=dict(orientation="h", y=1.05),
        )
        st.plotly_chart(fig_wx, use_container_width=True)
