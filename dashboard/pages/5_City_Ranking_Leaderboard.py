"""
National City Air Quality Leaderboard & Regional Comparisons.
Ranked bar charts, regional averages, disparity ratios, and CSV export.
"""

import sys
from pathlib import Path

_root = str(Path(__file__).resolve().parent.parent.parent)
if _root not in sys.path:
    sys.path.insert(0, _root)

import streamlit as st
import plotly.express as px

from dashboard.utils import (
    inject_custom_css,
    fetch_latest_rankings,
    get_color_for_aqi,
    NAQI_BENCHMARKS,
)

st.set_page_config(page_title="City Leaderboard", page_icon="🏆", layout="wide")
inject_custom_css()

st.title("🏆 National City AQI Leaderboard")
st.caption("Real-time ranking of all 20 monitored Indian cities, sorted from most polluted to cleanest.")

df = fetch_latest_rankings()

if df.empty:
    st.warning("⚠️ No rankings available in the warehouse. Please run the Airflow pipeline (`make backfill`).")
else:
    # Top KPI Disparity Bar
    most_p = df.iloc[0]
    least_p = df.iloc[-1]
    disparity_ratio = round(most_p["us_aqi"] / max(least_p["us_aqi"], 1), 1)

    k1, k2, k3 = st.columns(3)
    k1.metric(
        "Highest Pollution Rank #1",
        f"{most_p['city_name']}",
        f"AQI {most_p['us_aqi']} ({most_p['aqi_category']})",
        delta_color="inverse",
    )
    k2.metric(
        "Cleanest Municipal Rank #20",
        f"{least_p['city_name']}",
        f"AQI {least_p['us_aqi']} ({least_p['aqi_category']})",
        delta_color="normal",
    )
    k3.metric(
        "Pollution Disparity Ratio",
        f"{disparity_ratio}x",
        f"{most_p['city_name']} vs {least_p['city_name']}",
        delta_color="off",
    )

    st.markdown("<br/>", unsafe_allow_html=True)

    # Filter Controls
    col_f1, col_f2 = st.columns([1.5, 2.5])
    with col_f1:
        regions = ["All Regions"] + sorted(list(df["region"].dropna().unique()))
        selected_region = st.selectbox("Filter Region:", regions, key="lb_region")
    with col_f2:
        sort_order = st.radio(
            "Sort Direction:", ["Most Polluted to Cleanest", "Cleanest to Most Polluted"], horizontal=True
        )

    filtered = df if selected_region == "All Regions" else df[df["region"] == selected_region]
    ascending_sort = True if sort_order == "Cleanest to Most Polluted" else False
    plot_df = filtered.sort_values(by="us_aqi", ascending=ascending_sort)

    # Bar chart of AQI with exact NAQI colors
    color_map = {k: v["color"] for k, v in NAQI_BENCHMARKS.items()}

    fig = px.bar(
        plot_df,
        x="us_aqi",
        y="city_name",
        orientation="h",
        color="aqi_category",
        color_discrete_map=color_map,
        labels={"us_aqi": "US AQI", "city_name": "City", "aqi_category": "NAQI Category"},
        title="Live AQI Index by City",
        text="us_aqi",
    )
    fig.update_layout(
        height=580,
        margin={"r": 20, "t": 40, "l": 20, "b": 20},
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        xaxis=dict(title="Air Quality Index (AQI)", gridcolor="rgba(255,255,255,0.06)"),
        yaxis=dict(title="", gridcolor="rgba(255,255,255,0.06)", autorange="reversed" if not ascending_sort else True),
        legend=dict(orientation="h", y=1.05),
    )
    fig.update_traces(textposition="outside")
    st.plotly_chart(fig, use_container_width=True)

    # Regional Average Breakdown
    st.markdown("<br/>", unsafe_allow_html=True)
    st.subheader("🌐 Regional Air Quality Summary")
    reg_summary = (
        df.groupby("region")
        .agg(
            avg_aqi=("us_aqi", "mean"),
            max_aqi=("us_aqi", "max"),
            avg_pm25=("pm2_5", "mean"),
            city_count=("city_name", "count"),
        )
        .reset_index()
        .round(1)
    )

    r_cols = st.columns(len(reg_summary))
    for i, row in reg_summary.iterrows():
        with r_cols[i]:
            c_color = get_color_for_aqi(row["avg_aqi"])
            st.markdown(
                f"""
            <div class="glass-card" style="border-top: 3px solid {c_color}; text-align: center;">
                <div style="font-weight: 700; color: #fff; font-size: 1rem;">{row['region']} India</div>
                <div style="font-size: 1.8rem; font-weight: 800; color: {c_color}; margin: 4px 0;">{row['avg_aqi']}</div>
                <div style="font-size: 0.75rem; color: #94a3b8;">Avg PM2.5: {row['avg_pm25']} µg/m³<br/>{int(row['city_count'])} Cities Tracked</div>
            </div>
            """,
                unsafe_allow_html=True,
            )

    # Downloadable Leaderboard Data Table
    st.markdown("<br/>", unsafe_allow_html=True)
    st.subheader("📋 Leaderboard Registry & Data Export")

    export_df = filtered[
        [
            "rank_most_polluted",
            "city_name",
            "state",
            "region",
            "us_aqi",
            "aqi_category",
            "pm2_5",
            "pm10",
            "temperature_2m",
            "relative_humidity_2m",
            "wind_speed_10m",
        ]
    ].rename(
        columns={
            "rank_most_polluted": "National Rank",
            "city_name": "City",
            "state": "State",
            "region": "Region",
            "us_aqi": "US AQI",
            "aqi_category": "Category",
            "pm2_5": "PM2.5 (µg/m³)",
            "pm10": "PM10 (µg/m³)",
            "temperature_2m": "Temp (°C)",
            "relative_humidity_2m": "Humidity (%)",
            "wind_speed_10m": "Wind (km/h)",
        }
    )

    st.dataframe(export_df, use_container_width=True, hide_index=True)

    csv_data = export_df.to_csv(index=False).encode("utf-8")
    st.download_button(
        label="📥 Export Leaderboard as CSV",
        data=csv_data,
        file_name="bharat_aqi_leaderboard.csv",
        mime="text/csv",
    )
