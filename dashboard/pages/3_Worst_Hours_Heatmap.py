"""
Worst Hours Pollution Heatmap.
Diurnal cycle analysis, morning/evening smog peaks, and thermal inversion physics.
"""

import sys
from pathlib import Path

_root = str(Path(__file__).resolve().parent.parent.parent)
if _root not in sys.path:
    sys.path.insert(0, _root)

import streamlit as st
import plotly.express as px
import pandas as pd

from dashboard.utils import (
    inject_custom_css,
    fetch_worst_hours,
    fetch_hourly_data,
)

st.set_page_config(page_title="Worst Hours Heatmap", page_icon="🕒", layout="wide")
inject_custom_css()

st.title("🕒 Worst Hours Diurnal Heatmap")
st.caption("24-Hour Diurnal Cycle Matrix exposing nocturnal thermal inversion traps and rush-hour smog accumulation.")

df_worst = fetch_worst_hours()

if df_worst.empty:
    df_raw = fetch_hourly_data()
    if not df_raw.empty:
        df_worst = df_raw.groupby(["city_name", "hour"])["us_aqi"].mean().reset_index()
        df_worst.rename(columns={"hour": "hour_of_day", "us_aqi": "avg_aqi"}, inplace=True)
        df_worst["avg_pm2_5"] = df_raw.groupby(["city_name", "hour"])["pm2_5"].mean().values
        df_worst["is_peak_pollution_hour"] = False

if df_worst.empty:
    st.warning("⚠️ No hourly records available to compute diurnal heatmaps. Run the pipeline (`make backfill`).")
else:
    # Heatmap Pivot
    pivot_df = df_worst.pivot(index="city_name", columns="hour_of_day", values="avg_aqi").fillna(0)
    hour_labels = [f"{h:02d}:00" for h in pivot_df.columns]

    fig = px.imshow(
        pivot_df,
        labels=dict(x="Hour of Day (IST)", y="Municipal Hub", color="Average AQI"),
        x=hour_labels,
        y=pivot_df.index,
        color_continuous_scale=[
            [0.0, "#00e676"],
            [0.2, "#ffd600"],
            [0.4, "#ff9100"],
            [0.6, "#ff1744"],
            [1.0, "#b388ff"],
        ],
        aspect="auto",
        title="24-Hour Diurnal Smog Matrix (Average AQI by Hour IST)",
    )
    fig.update_layout(
        height=620,
        margin={"r": 20, "t": 40, "l": 20, "b": 30},
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        xaxis=dict(gridcolor="rgba(255,255,255,0.06)"),
        yaxis=dict(gridcolor="rgba(255,255,255,0.06)"),
    )
    st.plotly_chart(fig, use_container_width=True)

    # Scientific Atmospheric Explanation
    st.markdown(
        """
    <div class="glass-card" style="border-left: 4px solid #00b0ff; margin-top: 10px;">
        <div style="font-size: 1rem; font-weight: 700; color: #00b0ff; margin-bottom: 6px;">
            🔬 Atmospheric Dynamics: Why is Smog Worst Between 07:00 - 09:00 IST?
        </div>
        <div style="font-size: 0.88rem; color: #cbd5e1; line-height: 1.5;">
            1. <strong>Nocturnal Thermal Inversion:</strong> During the night, radiative ground cooling creates a layer of cold air trapped underneath warm air aloft. This eliminates vertical atmospheric convection and prevents particulate dispersion.<br/>
            2. <strong>Morning Rush Hour Collision:</strong> When early-morning vehicular emissions, domestic heating, and industrial boilers fire up, pollutants are trapped inside a compressed Planetary Boundary Layer (PBL) barely 100–200 meters deep.<br/>
            3. <strong>Solar Convection Relief:</strong> By 12:00–15:00 IST, solar irradiance heats the soil, breaking the thermal inversion and elevating the boundary layer to over 1,500 meters, which dilutes ground-level smog.
        </div>
    </div>
    """,
        unsafe_allow_html=True,
    )

    # Peak Pollution Hour Leaderboard by City
    st.markdown("<br/>", unsafe_allow_html=True)
    st.subheader("⚡ Peak Smog Window by City")

    peak_hours_list = []
    for city, group in df_worst.groupby("city_name"):
        worst_row = group.sort_values(by="avg_aqi", ascending=False).iloc[0]
        peak_hours_list.append(
            {
                "City": city,
                "Worst Hour (IST)": f"{int(worst_row['hour_of_day']):02d}:00 IST",
                "Peak Avg AQI": round(worst_row["avg_aqi"], 1),
                "Peak PM2.5": round(worst_row.get("avg_pm2_5", 0), 1),
            }
        )
    peak_df = pd.DataFrame(peak_hours_list).sort_values(by="Peak Avg AQI", ascending=False)

    st.dataframe(
        peak_df,
        use_container_width=True,
        hide_index=True,
        column_config={
            "Peak Avg AQI": st.column_config.ProgressColumn(
                "Peak Avg AQI",
                format="%.1f",
                min_value=0,
                max_value=500,
            ),
        },
    )
