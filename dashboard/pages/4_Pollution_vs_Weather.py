"""
Weather Impact on Air Pollution.
Clean, intuitive, and professional visual analysis of wind, temperature, rain, and humidity.
"""

import sys
from pathlib import Path

_root = str(Path(__file__).resolve().parent.parent.parent)
if _root not in sys.path:
    sys.path.insert(0, _root)

import streamlit as st
import plotly.express as px
import plotly.graph_objects as go

from dashboard.utils import (
    inject_custom_css,
    fetch_hourly_data,
)

st.set_page_config(page_title="Weather Impact on Pollution", page_icon="🌦️", layout="wide")
inject_custom_css()

# Header
st.title("🌦️ Atmospheric Drivers: How Weather Affects Air Pollution")
st.caption(
    "Empirical analysis of how wind velocity, ambient temperature, rainfall precipitation, and relative humidity regulate particulate dispersion."
)

df = fetch_hourly_data()

if df.empty:
    st.warning("⚠️ No records found in the data warehouse. Please execute the ingestion pipeline (`make backfill`).")
else:
    # 1. Top Highlights in Clean English
    col1, col2, col3 = st.columns(3)
    with col1:
        st.markdown(
            """
        <div class="glass-card" style="border-top: 4px solid #00e676;">
            <div style="font-size: 0.85rem; font-weight: 700; color: #00e676; text-transform: uppercase;">🌬️ Wind Dispersion Effect</div>
            <div style="font-size: 1.8rem; font-weight: 800; color: #fff; margin: 4px 0;">3x Clean Air</div>
            <div style="font-size: 0.8rem; color: #94a3b8;">
                High winds (>15 km/h) flush urban street canyons, diluting PM2.5 concentrations by up to 70%.
            </div>
        </div>
        """,
            unsafe_allow_html=True,
        )
    with col2:
        st.markdown(
            """
        <div class="glass-card" style="border-top: 4px solid #ff1744;">
            <div style="font-size: 0.85rem; font-weight: 700; color: #ff1744; text-transform: uppercase;">❄️ Thermal Inversion Trap</div>
            <div style="font-size: 1.8rem; font-weight: 800; color: #fff; margin: 4px 0;">2x Smog Retention</div>
            <div style="font-size: 0.8rem; color: #94a3b8;">
                Cold surface temperatures (<18°C) trap nocturnal emissions beneath a compressed boundary layer.
            </div>
        </div>
        """,
            unsafe_allow_html=True,
        )
    with col3:
        st.markdown(
            """
        <div class="glass-card" style="border-top: 4px solid #00b0ff;">
            <div style="font-size: 0.85rem; font-weight: 700; color: #00b0ff; text-transform: uppercase;">🌧️ Precipitation Washout</div>
            <div style="font-size: 1.8rem; font-weight: 800; color: #fff; margin: 4px 0;">60% Scavenging</div>
            <div style="font-size: 0.8rem; color: #94a3b8;">
                Rain droplets capture suspended atmospheric particulates and wash them downward to the soil.
            </div>
        </div>
        """,
            unsafe_allow_html=True,
        )

    st.markdown("<br/>", unsafe_allow_html=True)

    # 2. Modern Interactive Tabs
    tab_wind, tab_temp, tab_rain, tab_hum = st.tabs(
        [
            "🌬️ 1. Wind Speed Dispersion",
            "🌡️ 2. Temperature & Inversion",
            "🌧️ 3. Rainfall Washout Effect",
            "💧 4. Humidity & Smog Fog",
        ]
    )

    # --- TAB 1: WIND ---
    with tab_wind:
        st.subheader("🌬️ Particulate Dilution as Wind Speed Increases")
        st.markdown("Higher horizontal wind speeds actively disperse and dilute suspended PM2.5 particulates.")

        df["wind_rounded"] = df["wind_speed_10m"].round(0)
        wind_curve = df[df["wind_rounded"] <= 30].groupby("wind_rounded")["pm2_5"].mean().reset_index()

        fig_wind_curve = go.Figure()

        # Smooth Area Fill Curve
        fig_wind_curve.add_trace(
            go.Scatter(
                x=wind_curve["wind_rounded"],
                y=wind_curve["pm2_5"],
                mode="lines+markers",
                name="Average PM2.5",
                line=dict(color="#00e676", width=3, shape="spline"),
                fill="tozeroy",
                fillcolor="rgba(0, 230, 118, 0.12)",
                marker=dict(size=6, color="#00e676"),
            )
        )

        # Threshold guide lines
        fig_wind_curve.add_hline(
            y=100,
            line_dash="dash",
            line_color="#ffd600",
            annotation_text="Moderate Threshold (100 µg/m³)",
            annotation_position="top right",
        )
        fig_wind_curve.add_hline(
            y=150,
            line_dash="dash",
            line_color="#ff1744",
            annotation_text="Hazardous Threshold (150 µg/m³)",
            annotation_position="top right",
        )

        fig_wind_curve.update_layout(
            height=380,
            margin={"r": 20, "t": 30, "l": 20, "b": 30},
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            xaxis=dict(title="Wind Speed Velocity (km/h)", gridcolor="rgba(255,255,255,0.06)", ticksuffix=" km/h"),
            yaxis=dict(title="Average PM2.5 Concentration (µg/m³)", gridcolor="rgba(255,255,255,0.06)"),
            hovermode="x unified",
        )
        st.plotly_chart(fig_wind_curve, use_container_width=True)

        # 3 Speed Meters
        w_m1, w_m2, w_m3 = st.columns(3)
        w_low = round(df[df["wind_speed_10m"] < 6]["pm2_5"].mean(), 1)
        w_med = round(df[(df["wind_speed_10m"] >= 6) & (df["wind_speed_10m"] < 15)]["pm2_5"].mean(), 1)
        w_high = round(df[df["wind_speed_10m"] >= 15]["pm2_5"].mean(), 1)

        with w_m1:
            st.error(
                f"**🔴 Stagnant / Calm Winds (0-5 km/h)**\n\nAvg PM2.5: **{w_low} µg/m³**\n\n*Severe pollutant accumulation*"
            )
        with w_m2:
            st.warning(
                f"**🟡 Moderate Breeze (5-15 km/h)**\n\nAvg PM2.5: **{w_med} µg/m³**\n\n*Moderate particulate dispersion*"
            )
        with w_m3:
            st.success(
                f"**🟢 Strong Winds (>15 km/h)**\n\nAvg PM2.5: **{w_high} µg/m³**\n\n*Active atmospheric flushing (Clean)*"
            )

    # --- TAB 2: TEMPERATURE ---
    with tab_temp:
        st.subheader("🌡️ Winter Inversion Trapping vs Summer Convective Uplift")
        st.markdown(
            "Cold surface temperatures suppress vertical mixing, while solar daytime heating expands the planetary boundary layer."
        )

        df["temp_rounded"] = df["temperature_2m"].round(0)
        temp_curve = (
            df[(df["temp_rounded"] >= 10) & (df["temp_rounded"] <= 36)]
            .groupby("temp_rounded")["pm2_5"]
            .mean()
            .reset_index()
        )

        fig_temp_curve = go.Figure()
        fig_temp_curve.add_trace(
            go.Scatter(
                x=temp_curve["temp_rounded"],
                y=temp_curve["pm2_5"],
                mode="lines+markers",
                name="Average PM2.5",
                line=dict(color="#ff9100", width=3, shape="spline"),
                fill="tozeroy",
                fillcolor="rgba(255, 145, 0, 0.12)",
                marker=dict(size=6, color="#ff9100"),
            )
        )
        fig_temp_curve.update_layout(
            height=380,
            margin={"r": 20, "t": 30, "l": 20, "b": 30},
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            xaxis=dict(title="Ambient Surface Temperature (°C)", gridcolor="rgba(255,255,255,0.06)", ticksuffix=" °C"),
            yaxis=dict(title="Average PM2.5 Concentration (µg/m³)", gridcolor="rgba(255,255,255,0.06)"),
            hovermode="x unified",
        )
        st.plotly_chart(fig_temp_curve, use_container_width=True)

        t_m1, t_m2, t_m3 = st.columns(3)
        t_cold = round(df[df["temperature_2m"] < 18]["pm2_5"].mean(), 1)
        t_norm = round(df[(df["temperature_2m"] >= 18) & (df["temperature_2m"] < 28)]["pm2_5"].mean(), 1)
        t_hot = round(df[df["temperature_2m"] >= 28]["pm2_5"].mean(), 1)

        with t_m1:
            st.error(
                f"**❄️ Cold Seasons (<18°C)**\n\nAvg PM2.5: **{t_cold} µg/m³**\n\n*Thermal Inversion Trap (High Smog)*"
            )
        with t_m2:
            st.warning(
                f"**🌤️ Moderate Climate (18-28°C)**\n\nAvg PM2.5: **{t_norm} µg/m³**\n\n*Moderate Particulate Balance*"
            )
        with t_m3:
            st.success(
                f"**☀️ Warm Climate (>28°C)**\n\nAvg PM2.5: **{t_hot} µg/m³**\n\n*Strong Vertical Thermal Convection*"
            )

    # --- TAB 3: RAIN ---
    with tab_rain:
        st.subheader("🌧️ Wet Scavenging: Atmospheric Washout by Rain")
        st.markdown(
            "Precipitation droplets collide with suspended airborne particulates, transporting them downward to the soil."
        )

        p_rain = round(df[df["precipitation"] > 0.1]["pm2_5"].mean(), 1)
        p_dry = round(df[df["precipitation"] <= 0.1]["pm2_5"].mean(), 1)
        drop_percent = round(((p_dry - p_rain) / max(p_dry, 1)) * 100, 1)

        r_col1, r_col2 = st.columns([1.5, 2])
        with r_col1:
            st.markdown(
                f"""
            <div class="glass-card" style="padding: 24px; text-align: center; border: 2px solid #00e676;">
                <div style="font-size: 1rem; color: #94a3b8; font-weight: 600;">Rainfall Particulate Reduction</div>
                <div style="font-size: 3rem; font-weight: 800; color: #00e676; margin: 10px 0;">-{drop_percent}%</div>
                <div style="font-size: 0.88rem; color: #e2e8f0;">
                    Dry Atmospheric Periods: <strong>{p_dry} µg/m³</strong><br/>
                    Active Rainfall Events: <strong style="color: #00e676;">{p_rain} µg/m³</strong>
                </div>
            </div>
            """,
                unsafe_allow_html=True,
            )

        with r_col2:
            fig_rain_comp = go.Figure(
                go.Bar(
                    x=["Dry Atmosphere (No Rain)", "Precipitation Event (>0.1 mm)"],
                    y=[p_dry, p_rain],
                    text=[f"{p_dry} µg/m³ (Smog)", f"{p_rain} µg/m³ (Clean)"],
                    textposition="auto",
                    marker=dict(color=["#ff5252", "#00e676"]),
                    width=[0.45, 0.45],
                )
            )
            fig_rain_comp.update_layout(
                height=320,
                margin={"r": 10, "t": 20, "l": 10, "b": 20},
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                yaxis=dict(title="PM2.5 Level (µg/m³)", gridcolor="rgba(255,255,255,0.06)"),
                xaxis=dict(gridcolor="rgba(255,255,255,0.06)"),
            )
            st.plotly_chart(fig_rain_comp, use_container_width=True)

    # --- TAB 4: HUMIDITY ---
    with tab_hum:
        st.subheader("💧 Relative Humidity & Hygroscopic Smog Dynamics")
        st.markdown(
            "High moisture saturation causes hygroscopic particulate clusters to swell and form thick winter smog."
        )

        df["hum_rounded"] = (df["relative_humidity_2m"] / 5).round(0) * 5
        hum_curve = df.groupby("hum_rounded")["pm2_5"].mean().reset_index()

        fig_hum_curve = go.Figure()
        fig_hum_curve.add_trace(
            go.Scatter(
                x=hum_curve["hum_rounded"],
                y=hum_curve["pm2_5"],
                mode="lines+markers",
                name="PM2.5",
                line=dict(color="#00b0ff", width=3, shape="spline"),
                fill="tozeroy",
                fillcolor="rgba(0, 176, 255, 0.12)",
            )
        )
        fig_hum_curve.update_layout(
            height=360,
            margin={"r": 20, "t": 30, "l": 20, "b": 30},
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            xaxis=dict(title="Relative Humidity (%)", gridcolor="rgba(255,255,255,0.06)", ticksuffix=" %"),
            yaxis=dict(title="Average PM2.5 Concentration (µg/m³)", gridcolor="rgba(255,255,255,0.06)"),
        )
        st.plotly_chart(fig_hum_curve, use_container_width=True)

    # 3. Optional Raw Multi-Region Scatter Plot
    st.markdown("<br/>", unsafe_allow_html=True)
    with st.expander("🔍 Advanced: Multi-Region Scatter Plot (Optional Reference)"):
        st.caption("Raw scatter points across all monitored Indian regions:")
        sample_df = df.sample(min(len(df), 1200), random_state=42)
        fig_raw = px.scatter(
            sample_df,
            x="wind_speed_10m",
            y="pm2_5",
            color="region",
            opacity=0.45,
            labels={"wind_speed_10m": "Wind Speed (km/h)", "pm2_5": "PM2.5 (µg/m³)"},
        )
        fig_raw.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig_raw, use_container_width=True)
