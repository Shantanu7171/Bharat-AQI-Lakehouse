{{ config(materialized='table') }}

WITH distinct_cities AS (
    SELECT DISTINCT
        city_id,
        city_name,
        state,
        region,
        latitude,
        longitude
    FROM {{ source('silver', 'silver_air_quality_weather') }}
)

SELECT
    city_id,
    city_name,
    state,
    region,
    latitude,
    longitude,
    'Asia/Kolkata' AS timezone,
    CURRENT_TIMESTAMP AS dbt_updated_at
FROM distinct_cities
WHERE city_name IS NOT NULL
