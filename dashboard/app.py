"""
Bharat AQI Lakehouse - Main Streamlit Application Entrypoint.
Executive Summary, National Health Advisory, and Navigation Hub.
"""

import sys
from pathlib import Path

# Ensure project root is in sys.path for Streamlit Cloud
_root = str(Path(__file__).resolve().parent.parent)
if _root not in sys.path:
    sys.path.insert(0, _root)

import streamlit as st

from dashboard.utils import (
    inject_custom_css,
    fetch_latest_rankings,
    get_color_for_aqi,
    get_health_advisory,
    NAQI_BENCHMARKS,
)

st.set_page_config(
    page_title="Bharat AQI Lakehouse",
    page_icon="🇮🇳",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Apply sleek enterprise styling
inject_custom_css()

# Header Section
col_head, col_sync = st.columns([3, 1])
with col_head:
    st.title("🇮🇳 Bharat AQI Lakehouse")
    st.caption("Production Environmental Telemetry & Data Engineering Platform • Medallion Architecture")
with col_sync:
    st.markdown(
        """
    <div style="text-align: right; padding-top: 10px;">
        <div class="live-indicator">
            <div class="pulse-dot"></div>
            <span>Live Lakehouse Sync</span>
        </div>
        <div style="font-size: 0.78rem; color: #94a3b8; margin-top: 4px;">
            Open-Meteo • MinIO S3 • Postgres 16
        </div>
    </div>
    """,
        unsafe_allow_html=True,
    )

# Fetch latest data
df_rankings = fetch_latest_rankings()

if df_rankings.empty:
    st.warning("⚠️ Waiting for data warehouse sync. Please execute the Airflow pipeline (`make backfill`).")
else:
    most_polluted = df_rankings.iloc[0]
    least_polluted = df_rankings.iloc[-1]
    avg_aqi = round(df_rankings["us_aqi"].mean(), 1)
    hazardous_count = (df_rankings["us_aqi"] >= 200).sum()
    severe_count = (df_rankings["us_aqi"] >= 300).sum()

    # 1. Executive KPI Cards
    k1, k2, k3, k4 = st.columns(4)
    with k1:
        color_p = get_color_for_aqi(most_polluted["us_aqi"])
        st.markdown(
            f"""
        <div class="glass-card">
            <div class="kpi-title">🚨 Critical Pollution Peak</div>
            <div class="kpi-value" style="color: {color_p};">{most_polluted['city_name']}</div>
            <div class="kpi-subtitle">
                <span class="naqi-badge" style="background: {color_p}; color: #000;">AQI {most_polluted['us_aqi']}</span>
                <span>{most_polluted['aqi_category']}</span>
            </div>
            <div style="font-size: 0.75rem; color: #94a3b8; margin-top: 6px;">
                PM2.5: {most_polluted['pm2_5']} µg/m³ • Temp: {most_polluted['temperature_2m']}°C
            </div>
        </div>
        """,
            unsafe_allow_html=True,
        )

    with k2:
        color_c = get_color_for_aqi(least_polluted["us_aqi"])
        st.markdown(
            f"""
        <div class="glass-card">
            <div class="kpi-title">🌿 Cleanest Monitored City</div>
            <div class="kpi-value" style="color: {color_c};">{least_polluted['city_name']}</div>
            <div class="kpi-subtitle">
                <span class="naqi-badge" style="background: {color_c}; color: #000;">AQI {least_polluted['us_aqi']}</span>
                <span>{least_polluted['aqi_category']}</span>
            </div>
            <div style="font-size: 0.75rem; color: #94a3b8; margin-top: 6px;">
                PM2.5: {least_polluted['pm2_5']} µg/m³ • Region: {least_polluted['region']}
            </div>
        </div>
        """,
            unsafe_allow_html=True,
        )

    with k3:
        color_avg = get_color_for_aqi(avg_aqi)
        st.markdown(
            f"""
        <div class="glass-card">
            <div class="kpi-title">📊 National Composite AQI</div>
            <div class="kpi-value" style="color: {color_avg};">{avg_aqi}</div>
            <div class="kpi-subtitle">
                <span>Weighted average across 20 cities</span>
            </div>
            <div style="font-size: 0.75rem; color: #94a3b8; margin-top: 6px;">
                Total Monitored Hubs: 20 Indian Metros
            </div>
        </div>
        """,
            unsafe_allow_html=True,
        )

    with k4:
        st.markdown(
            f"""
        <div class="glass-card">
            <div class="kpi-title">⚠️ Cities Crossing Alert (&gt;200)</div>
            <div class="kpi-value" style="color: {'#ff1744' if hazardous_count > 0 else '#00e676'};">
                {hazardous_count} <span style="font-size: 1.1rem; color: #94a3b8;">/ 20</span>
            </div>
            <div class="kpi-subtitle">
                <span>{severe_count} in Severe Tier (&gt;300)</span>
            </div>
            <div style="font-size: 0.75rem; color: #94a3b8; margin-top: 6px;">
                Telegram Alert Cooldown: 6 Hours Enforced
            </div>
        </div>
        """,
            unsafe_allow_html=True,
        )

    st.markdown("<br/>", unsafe_allow_html=True)

    # 2. National Health Advisory Card based on Peak City
    peak_adv = get_health_advisory(most_polluted["aqi_category"])
    st.markdown(
        f"""
    <div class="health-advisory-box">
        <div style="font-weight: 700; color: #f59e0b; font-size: 1rem; margin-bottom: 4px;">
            🩺 National Health Advisory Bulletin (Based on Peak City: {most_polluted['city_name']} - {most_polluted['aqi_category']})
        </div>
        <div style="color: #e2e8f0; font-size: 0.88rem; line-height: 1.5;">
            <strong>Advisory:</strong> {peak_adv['advisory']}<br/>
            <strong>Recommended Action:</strong> {peak_adv['outdoor_activity']} {('⚠️ N95 Mask mandatory outdoors.' if peak_adv['mask_required'] else '')}
        </div>
    </div>
    """,
        unsafe_allow_html=True,
    )

    # 3. Interactive Filters and Snapshot Table
    st.subheader("⚡ Live National Air Quality Snapshot")
    f_col1, f_col2, f_col3 = st.columns([1.5, 1.5, 3])

    with f_col1:
        regions = ["All Regions"] + sorted(list(df_rankings["region"].dropna().unique()))
        sel_region = st.selectbox("Filter Region:", regions, key="home_region")
    with f_col2:
        categories = ["All Categories"] + sorted(list(df_rankings["aqi_category"].dropna().unique()))
        sel_cat = st.selectbox("Filter NAQI Category:", categories, key="home_cat")

    filtered_df = df_rankings.copy()
    if sel_region != "All Regions":
        filtered_df = filtered_df[filtered_df["region"] == sel_region]
    if sel_cat != "All Categories":
        filtered_df = filtered_df[filtered_df["aqi_category"] == sel_cat]

    display_df = filtered_df[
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
            "rank_most_polluted": "Rank",
            "city_name": "City",
            "state": "State",
            "region": "Region",
            "us_aqi": "US AQI",
            "aqi_category": "NAQI Category",
            "pm2_5": "PM2.5 (µg/m³)",
            "pm10": "PM10 (µg/m³)",
            "temperature_2m": "Temp (°C)",
            "relative_humidity_2m": "Humidity (%)",
            "wind_speed_10m": "Wind (km/h)",
        }
    )

    st.dataframe(
        display_df,
        use_container_width=True,
        hide_index=True,
        column_config={
            "US AQI": st.column_config.ProgressColumn(
                "US AQI",
                help="Air Quality Index (0-500 scale)",
                format="%d",
                min_value=0,
                max_value=500,
            ),
            "PM2.5 (µg/m³)": st.column_config.NumberColumn(
                "PM2.5 (µg/m³)",
                format="%.1f",
            ),
            "PM10 (µg/m³)": st.column_config.NumberColumn(
                "PM10 (µg/m³)",
                format="%.1f",
            ),
        },
    )

    # 4. Official CPCB Scale Benchmark Legend
    st.markdown("<br/>", unsafe_allow_html=True)
    st.subheader("📚 CPCB National Air Quality Index (NAQI) Scale Reference")

    b_cols = st.columns(6)
    benchmarks_list = list(NAQI_BENCHMARKS.items())
    for i, (cat_name, cat_info) in enumerate(benchmarks_list):
        with b_cols[i]:
            st.markdown(
                f"""
            <div style="background: {cat_info['bg_color']}; border-top: 3px solid {cat_info['color']}; padding: 10px; border-radius: 6px; text-align: center;">
                <div style="font-size: 0.8rem; font-weight: 700; color: {cat_info['color']};">{cat_name}</div>
                <div style="font-size: 1.1rem; font-weight: 800; color: #fff; margin: 4px 0;">{cat_info['range'][0]} - {cat_info['range'][1]}</div>
                <div style="font-size: 0.72rem; color: #cbd5e1; line-height: 1.2;">{cat_info['icon']} {cat_info['advisory'][:40]}...</div>
            </div>
            """,
                unsafe_allow_html=True,
            )

    # 5. Quick Navigation to Specialized Modules
    st.markdown("<br/>", unsafe_allow_html=True)
    st.subheader("🧭 Analytics Portals & Deep Dives")
    nav1, nav2, nav3 = st.columns(3)
    with nav1:
        st.info(
            "🗺️ **[National Overview Map](India_Overview_Map)**\n\nInteractive geospatial map of India with real-time sensor bubbles and atmospheric inspection."
        )
        st.info(
            "📈 **[City Trend Explorer](City_Trend_Explorer)**\n\nHourly time-series with rolling 24h moving averages, NAQI danger zones, and weather overlays."
        )
    with nav2:
        st.info(
            "🕒 **[Worst Hours Heatmap](Worst_Hours_Heatmap)**\n\n24-hour diurnal matrix revealing rush-hour smog accumulation and thermal inversion traps."
        )
        st.info(
            "🌦️ **[Pollution vs Weather](Pollution_vs_Weather)**\n\nAtmospheric physics scatter plots analyzing wind dispersion, humidity growth, and rain washout."
        )
    with nav3:
        st.info(
            "🏆 **[City Leaderboard](City_Ranking_Leaderboard)**\n\nRanked bar charts, regional comparisons, and full data export capabilities."
        )
        st.info(
            "🩺 **[Pipeline Health & Telemetry](Pipeline_Health)**\n\nMedallion storage volumetrics, Great Expectations validation logs, and Telegram alert history."
        )
