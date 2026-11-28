{{ config(materialized='table') }}

WITH latest_timestamp AS (
    SELECT MAX(timestamp_ist) AS max_ts
    FROM {{ ref('fct_air_quality_hourly') }}
),

latest_records AS (
    SELECT
        f.city_name,
        f.state,
        f.region,
        f.timestamp_ist AS latest_timestamp_ist,
        f.us_aqi,
        f.pm2_5,
        f.pm10,
        f.temperature_2m,
        f.relative_humidity_2m,
        f.wind_speed_10m,
        f.aqi_category
    FROM {{ ref('fct_air_quality_hourly') }} f
    INNER JOIN latest_timestamp lt ON f.timestamp_ist = lt.max_ts
)

SELECT
    city_name,
    state,
    region,
    latest_timestamp_ist,
    us_aqi,
    pm2_5,
    pm10,
    temperature_2m,
    relative_humidity_2m,
    wind_speed_10m,
    aqi_category,
    DENSE_RANK() OVER (ORDER BY us_aqi DESC) AS rank_most_polluted,
    DENSE_RANK() OVER (ORDER BY us_aqi ASC) AS rank_least_polluted,
    CURRENT_TIMESTAMP AS dbt_updated_at
FROM latest_records
ORDER BY rank_most_polluted ASC
