"""
India Geospatial Air Quality Overview Map.
Interactive Mapbox visualization with city inspector and atmospheric gauges.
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
    fetch_latest_rankings,
    get_color_for_aqi,
    get_health_advisory,
    NAQI_BENCHMARKS,
)
from src.utils.config_loader import load_cities_config

st.set_page_config(page_title="India Overview Map", page_icon="🗺️", layout="wide")
inject_custom_css()

st.title("🗺️ National Air Quality Map - India")
st.caption(
    "Live geospatial distribution of Air Quality Index (AQI) and meteorological conditions across 20 Indian Municipal Hubs."
)

cities = load_cities_config()
city_coords = {c.name: {"lat": c.latitude, "lon": c.longitude, "state": c.state, "region": c.region} for c in cities}

df_rankings = fetch_latest_rankings()

if df_rankings.empty:
    st.warning("⚠️ No warehouse records available. Please trigger pipeline ingestion (`make backfill`).")
else:
    # Enrich coordinates
    df_rankings["latitude"] = df_rankings["city_name"].map(lambda c: city_coords.get(c, {}).get("lat", 20.0))
    df_rankings["longitude"] = df_rankings["city_name"].map(lambda c: city_coords.get(c, {}).get("lon", 78.0))

    # Controls Row
    c_map1, c_map2 = st.columns([1, 3])
    with c_map1:
        map_style = st.selectbox(
            "Base Map Style:",
            ["carto-darkmatter", "carto-positron", "open-street-map"],
            index=0,
        )
    with c_map2:
        regions = ["All Regions"] + sorted(list(df_rankings["region"].dropna().unique()))
        selected_reg = st.selectbox("Highlight Region:", regions)

    filtered_map_df = (
        df_rankings if selected_reg == "All Regions" else df_rankings[df_rankings["region"] == selected_reg]
    )

    # Mapbox Scatter Plot
    color_discrete_map = {k: v["color"] for k, v in NAQI_BENCHMARKS.items()}

    fig = px.scatter_map(
        filtered_map_df,
        lat="latitude",
        lon="longitude",
        size="us_aqi",
        color="aqi_category",
        color_discrete_map=color_discrete_map,
        hover_name="city_name",
        hover_data={
            "latitude": False,
            "longitude": False,
            "state": True,
            "region": True,
            "us_aqi": True,
            "aqi_category": True,
            "pm2_5": ":.1f",
            "pm10": ":.1f",
            "temperature_2m": ":.1f",
            "relative_humidity_2m": ":.1f",
            "wind_speed_10m": ":.1f",
        },
        zoom=4.0,
        center={"lat": 22.8, "lon": 79.5},
        map_style=map_style,
        title="Live AQI & Particulate Concentration",
        size_max=32,
    )
    fig.update_layout(
        height=620,
        margin={"r": 0, "t": 30, "l": 0, "b": 0},
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1,
            title=dict(text="NAQI Category: "),
        ),
    )
    st.plotly_chart(fig, use_container_width=True)

    # City Deep-Dive Inspector
    st.markdown("<br/>", unsafe_allow_html=True)
    st.subheader("🔍 Interactive City Atmosphere Inspector")

    inspect_col1, inspect_col2 = st.columns([1, 2])
    with inspect_col1:
        selected_city_name = st.selectbox(
            "Select City to Inspect:",
            df_rankings["city_name"].tolist(),
            index=0,
        )
        city_row = df_rankings[df_rankings["city_name"] == selected_city_name].iloc[0]
        city_color = get_color_for_aqi(city_row["us_aqi"])
        adv = get_health_advisory(city_row["aqi_category"])

        st.markdown(
            f"""
        <div class="glass-card" style="border-left: 5px solid {city_color};">
            <div style="font-size: 1.3rem; font-weight: 800; color: #fff;">{city_row['city_name']}</div>
            <div style="font-size: 0.85rem; color: #94a3b8; margin-bottom: 8px;">{city_row['state']} • {city_row['region']} India</div>
            <div style="display: flex; gap: 8px; align-items: center; margin-bottom: 12px;">
                <span class="naqi-badge" style="background: {city_color}; color: #000; font-size: 0.85rem;">AQI {city_row['us_aqi']}</span>
                <span style="font-weight: 700; color: {city_color};">{city_row['aqi_category']}</span>
            </div>
            <div style="font-size: 0.82rem; color: #cbd5e1; line-height: 1.4;">
                <strong>Health Notice:</strong> {adv['advisory']}
            </div>
        </div>
        """,
            unsafe_allow_html=True,
        )

    with inspect_col2:
        # Gauge Meter for Selected City
        fig_gauge = go.Figure(
            go.Indicator(
                mode="gauge+number",
                value=city_row["us_aqi"],
                title={
                    "text": f"AQI Index Level ({city_row['aqi_category']})",
                    "font": {"size": 16, "color": "#cbd5e1"},
                },
                number={"suffix": " AQI", "font": {"size": 28, "color": city_color}},
                gauge={
                    "axis": {"range": [0, 500], "tickwidth": 1, "tickcolor": "#94a3b8"},
                    "bar": {"color": city_color, "thickness": 0.28},
                    "bgcolor": "rgba(255,255,255,0.05)",
                    "borderwidth": 1,
                    "bordercolor": "rgba(255,255,255,0.1)",
                    "steps": [
                        {"range": [0, 50], "color": "rgba(0, 230, 118, 0.2)"},
                        {"range": [50, 100], "color": "rgba(118, 255, 3, 0.2)"},
                        {"range": [100, 200], "color": "rgba(255, 214, 0, 0.2)"},
                        {"range": [200, 300], "color": "rgba(255, 145, 0, 0.2)"},
                        {"range": [300, 400], "color": "rgba(255, 23, 68, 0.2)"},
                        {"range": [400, 500], "color": "rgba(179, 136, 255, 0.2)"},
                    ],
                    "threshold": {
                        "line": {"color": "#ff1744", "width": 3},
                        "thickness": 0.75,
                        "value": 200,
                    },
                },
            )
        )
        fig_gauge.update_layout(height=260, margin={"r": 20, "t": 30, "l": 20, "b": 10}, paper_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig_gauge, use_container_width=True)

    # Detailed metrics grid for the selected city
    m1, m2, m3, m4, m5, m6 = st.columns(6)
    m1.metric("PM2.5", f"{city_row['pm2_5']} µg/m³", help="Fine inhalable particles ≤ 2.5 µm")
    m2.metric("PM10", f"{city_row['pm10']} µg/m³", help="Inhalable particles ≤ 10 µm")
    m3.metric("NO₂", f"{city_row.get('nitrogen_dioxide', 'N/A')} µg/m³", help="Nitrogen Dioxide")
    m4.metric("SO₂", f"{city_row.get('sulphur_dioxide', 'N/A')} µg/m³", help="Sulphur Dioxide")
    m5.metric("Temperature", f"{city_row['temperature_2m']} °C")
    m6.metric("Wind Speed", f"{city_row['wind_speed_10m']} km/h")
