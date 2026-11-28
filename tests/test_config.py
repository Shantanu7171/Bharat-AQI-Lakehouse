"""Unit tests for configuration loading and validation."""

from src.utils.config_loader import load_cities_config, load_lakehouse_config


def test_cities_config_loads_all_20_cities():
    cities = load_cities_config()
    assert len(cities) == 20, f"Expected 20 cities, got {len(cities)}"

    city_names = [c.name for c in cities]
    expected_cities = [
        "Nagpur",
        "Delhi",
        "Mumbai",
        "Kolkata",
        "Chennai",
        "Bengaluru",
        "Hyderabad",
        "Pune",
        "Ahmedabad",
        "Jaipur",
        "Lucknow",
        "Kanpur",
        "Patna",
        "Bhopal",
        "Indore",
        "Chandigarh",
        "Surat",
        "Visakhapatnam",
        "Ranchi",
        "Guwahati",
    ]
    for exp in expected_cities:
        assert exp in city_names, f"Missing required city: {exp}"


def test_city_coordinates_within_india_geography():
    cities = load_cities_config()
    for c in cities:
        # Latitude for India: ~8N to ~37N
        assert 8.0 <= c.latitude <= 38.0, f"Latitude out of bounds for {c.name}: {c.latitude}"
        # Longitude for India: ~68E to ~98E
        assert 68.0 <= c.longitude <= 98.0, f"Longitude out of bounds for {c.name}: {c.longitude}"


def test_lakehouse_config_defaults():
    cfg = load_lakehouse_config()
    assert cfg.minio_bucket == "bharat-aqi-lakehouse"
    assert cfg.postgres_db == "warehouse"
    assert cfg.telegram_aqi_threshold == 200
