-- Custom dbt test: assert relative humidity is between 0% and 100%
SELECT
    city_name,
    timestamp_utc,
    relative_humidity_2m
FROM {{ ref('fct_air_quality_hourly') }}
WHERE relative_humidity_2m < 0.0 OR relative_humidity_2m > 100.0
