{{ config(materialized='table') }}

WITH daily_aggregated AS (
    SELECT
        date,
        city_name,
        state,
        region,
        ROUND(AVG(us_aqi), 1) AS avg_aqi,
        MAX(us_aqi) AS max_aqi,
        MIN(us_aqi) AS min_aqi,
        ROUND(AVG(pm2_5), 2) AS avg_pm2_5,
        MAX(pm2_5) AS max_pm2_5,
        ROUND(AVG(pm10), 2) AS avg_pm10,
        MAX(pm10) AS max_pm10,
        ROUND(AVG(temperature_2m), 2) AS avg_temperature_2m,
        ROUND(AVG(relative_humidity_2m), 2) AS avg_humidity_2m,
        ROUND(SUM(precipitation), 2) AS total_precipitation,
        ROUND(AVG(wind_speed_10m), 2) AS avg_wind_speed_10m,
        COUNT(*) AS hourly_observations_count
    FROM {{ ref('fct_air_quality_hourly') }}
    GROUP BY date, city_name, state, region
)

SELECT
    date,
    city_name,
    state,
    region,
    avg_aqi,
    max_aqi,
    min_aqi,
    avg_pm2_5,
    max_pm2_5,
    avg_pm10,
    max_pm10,
    avg_temperature_2m,
    avg_humidity_2m,
    total_precipitation,
    avg_wind_speed_10m,
    hourly_observations_count,
    CASE 
        WHEN avg_aqi <= 50 THEN 'Good'
        WHEN avg_aqi <= 100 THEN 'Satisfactory'
        WHEN avg_aqi <= 200 THEN 'Moderate'
        WHEN avg_aqi <= 300 THEN 'Poor'
        WHEN avg_aqi <= 400 THEN 'Very Poor'
        ELSE 'Severe'
    END AS aqi_category,
    CURRENT_TIMESTAMP AS dbt_updated_at
FROM daily_aggregated
