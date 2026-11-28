{{ config(materialized='table') }}

WITH silver_data AS (
    SELECT
        city_id,
        city_name,
        state,
        region,
        latitude,
        longitude,
        timestamp_utc,
        timestamp_ist,
        date,
        hour,
        pm2_5,
        pm10,
        nitrogen_dioxide,
        sulphur_dioxide,
        carbon_monoxide,
        ozone,
        us_aqi,
        european_aqi,
        temperature_2m,
        relative_humidity_2m,
        precipitation,
        wind_speed_10m,
        wind_direction_10m
    FROM {{ source('silver', 'silver_air_quality_weather') }}
)

SELECT
    s.city_id,
    s.city_name,
    s.state,
    s.region,
    s.latitude,
    s.longitude,
    s.timestamp_utc,
    s.timestamp_ist,
    s.date,
    s.hour,
    s.pm2_5,
    s.pm10,
    s.nitrogen_dioxide,
    s.sulphur_dioxide,
    s.carbon_monoxide,
    s.ozone,
    s.us_aqi,
    s.european_aqi,
    s.temperature_2m,
    s.relative_humidity_2m,
    s.precipitation,
    s.wind_speed_10m,
    s.wind_direction_10m,
    CASE 
        WHEN s.us_aqi <= 50 THEN 'Good'
        WHEN s.us_aqi <= 100 THEN 'Satisfactory'
        WHEN s.us_aqi <= 200 THEN 'Moderate'
        WHEN s.us_aqi <= 300 THEN 'Poor'
        WHEN s.us_aqi <= 400 THEN 'Very Poor'
        ELSE 'Severe'
    END AS aqi_category,
    CURRENT_TIMESTAMP AS dbt_updated_at
FROM silver_data s
INNER JOIN {{ ref('dim_city') }} c ON s.city_name = c.city_name
