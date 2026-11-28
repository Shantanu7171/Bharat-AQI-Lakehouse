{{ config(materialized='table') }}

WITH base AS (
    SELECT
        city_name,
        pm2_5,
        us_aqi,
        temperature_2m,
        relative_humidity_2m,
        wind_speed_10m,
        precipitation,
        CASE
            WHEN temperature_2m < 15.0 THEN 'Cold (<15°C)'
            WHEN temperature_2m < 25.0 THEN 'Mild (15-25°C)'
            WHEN temperature_2m < 35.0 THEN 'Warm (25-35°C)'
            ELSE 'Hot (>35°C)'
        END AS temp_band,
        CASE
            WHEN relative_humidity_2m < 40.0 THEN 'Low (<40%)'
            WHEN relative_humidity_2m < 70.0 THEN 'Medium (40-70%)'
            ELSE 'High (>70%)'
        END AS humidity_band,
        CASE
            WHEN wind_speed_10m < 5.0 THEN 'Calm (<5 km/h)'
            WHEN wind_speed_10m < 15.0 THEN 'Light (5-15 km/h)'
            WHEN wind_speed_10m < 25.0 THEN 'Moderate (15-25 km/h)'
            ELSE 'Strong (>25 km/h)'
        END AS wind_band,
        CASE
            WHEN precipitation > 0.1 THEN 'Rainy'
            ELSE 'Dry'
        END AS rain_condition
    FROM {{ ref('fct_air_quality_hourly') }}
    WHERE pm2_5 IS NOT NULL AND us_aqi IS NOT NULL
)

SELECT
    temp_band,
    humidity_band,
    wind_band,
    rain_condition,
    ROUND(AVG(pm2_5), 2) AS avg_pm2_5,
    ROUND(AVG(us_aqi), 1) AS avg_aqi,
    ROUND(MIN(pm2_5), 2) AS min_pm2_5,
    ROUND(MAX(pm2_5), 2) AS max_pm2_5,
    COUNT(*) AS observations_count,
    CURRENT_TIMESTAMP AS dbt_updated_at
FROM base
GROUP BY temp_band, humidity_band, wind_band, rain_condition
ORDER BY avg_pm2_5 DESC
