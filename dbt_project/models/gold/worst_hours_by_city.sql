{{ config(materialized='table') }}

WITH hourly_stats AS (
    SELECT
        city_name,
        hour AS hour_of_day,
        ROUND(AVG(us_aqi), 1) AS avg_aqi,
        MAX(us_aqi) AS max_aqi,
        ROUND(AVG(pm2_5), 2) AS avg_pm2_5,
        ROUND(AVG(pm10), 2) AS avg_pm10,
        ROUND(AVG(wind_speed_10m), 2) AS avg_wind_speed,
        COUNT(*) AS total_samples
    FROM {{ ref('fct_air_quality_hourly') }}
    GROUP BY city_name, hour
),

ranked_hours AS (
    SELECT
        city_name,
        hour_of_day,
        avg_aqi,
        max_aqi,
        avg_pm2_5,
        avg_pm10,
        avg_wind_speed,
        total_samples,
        DENSE_RANK() OVER (PARTITION BY city_name ORDER BY avg_aqi DESC) AS rank_worst_hour
    FROM hourly_stats
)

SELECT
    city_name,
    hour_of_day,
    avg_aqi,
    max_aqi,
    avg_pm2_5,
    avg_pm10,
    avg_wind_speed,
    total_samples,
    rank_worst_hour,
    CASE WHEN rank_worst_hour = 1 THEN TRUE ELSE FALSE END AS is_peak_pollution_hour,
    CURRENT_TIMESTAMP AS dbt_updated_at
FROM ranked_hours
