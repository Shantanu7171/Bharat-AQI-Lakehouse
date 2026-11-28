-- Custom dbt test: assert no negative AQI values exist in gold fact table
SELECT
    city_name,
    timestamp_utc,
    us_aqi
FROM {{ ref('fct_air_quality_hourly') }}
WHERE us_aqi < 0
