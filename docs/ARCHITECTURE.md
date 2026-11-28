# Bharat AQI Lakehouse: Architecture & Technical Design Document

## 1. Executive Summary
**Bharat AQI Lakehouse** is an end-to-end, production-grade Data Engineering platform providing hourly and historical air quality and meteorological observability across **20 major Indian municipal hubs**. It bridges environmental telemetry, atmospheric physics, and modern data stack (MDS) engineering principles to ingest, process, validate, model, and serve actionable air quality insights.

The platform is designed around the **Medallion Lakehouse Architecture**, decoupling compute from storage using an S3-compatible object store (MinIO), an analytical processing engine (PySpark), an operational relational data warehouse (PostgreSQL 16), a transformation and modeling framework (dbt Core), automated data quality enforcement (Great Expectations), and interactive presentation (Streamlit + Telegram Bot alerts).

---

## 2. High-Level Architecture Diagram (Mermaid)

```mermaid
flowchart TD
    subgraph Data_Sources["External Public Telemetry"]
        AQ_API["Open-Meteo Air Quality API<br/>(PM2.5, PM10, NO2, SO2, CO, O3, US/EU AQI)"]
        W_API["Open-Meteo Weather API<br/>(Temp, Humidity, Precip, Wind Spd/Dir)"]
    end

    subgraph Orchestration["Orchestration Engine (Apache Airflow 2.10.5)"]
        DAG1["aqi_hourly_medallion_pipeline<br/>(Dynamic Task Mapping per City)"]
        DAG2["aqi_historical_backfill<br/>(Chunked Safe Range Extraction)"]
    end

    subgraph Storage_MinIO["Lakehouse Storage (MinIO S3)"]
        subgraph Bronze_Layer["Bronze Layer (Raw JSON)"]
            BRONZE["s3://bharat-aqi-lakehouse/bronze/<br/>year=YYYY/month=MM/day=DD/hour=HH/city={name}.json"]
        end
        subgraph Silver_Layer["Silver Layer (Clean Parquet)"]
            SILVER["s3://bharat-aqi-lakehouse/silver/<br/>air_quality_weather/year_month=YYYY-MM/*.parquet"]
        end
    end

    subgraph Compute_Transform["Compute & Validation"]
        SPARK["PySpark Engine<br/>• Schema Enforcement<br/>• Deduplication<br/>• Range Clamping<br/>• IST & UTC Dual Timestamps"]
        GE["Great Expectations Suite<br/>• Uniqueness<br/>• Value Bounds<br/>• Set Integrity Checks"]
    end

    subgraph Warehouse["Data Warehouse (PostgreSQL 16)"]
        STG["stg_silver_air_quality_weather<br/>(Staging Table)"]
        SILVER_TBL["silver.silver_air_quality_weather<br/>(ON CONFLICT DO UPDATE)"]
        subgraph Gold_Layer["Gold Analytics (dbt Postgres)"]
            DIM_CITY["dim_city"]
            FCT_AQI["fct_air_quality_hourly"]
            DAILY_AQI["city_daily_aqi"]
            WORST_HOURS["worst_hours_by_city"]
            POLLUTION_WEATHER["pollution_vs_weather"]
            CITY_RANKING["city_ranking_latest"]
        end
    end

    subgraph Serving_Observability["Serving & Observability"]
        DASH["Streamlit Dashboard (Port 8501)<br/>• India Geospatial Map<br/>• City Trend Explorer<br/>• Diurnal Smog Heatmaps<br/>• Pipeline Health Monitor"]
        BOT["Telegram Alerting Bot<br/>• Hazardous Alerts (AQI > 200)<br/>• 6-Hour Spam Suppression Cooldown<br/>• Airflow DAG Failure Webhooks"]
    end

    %% Data Flow Connections
    AQ_API --> DAG1
    W_API --> DAG1
    AQ_API --> DAG2
    W_API --> DAG2

    DAG1 --> BRONZE
    DAG2 --> BRONZE

    BRONZE --> SPARK
    SPARK --> SILVER
    SILVER --> GE

    GE -- Passed --> STG
    STG -- Idempotent Upsert --> SILVER_TBL
    SILVER_TBL --> Gold_Layer

    Gold_Layer --> DASH
    SILVER_TBL --> BOT
    DAG1 -- On Failure --> BOT
```

---

## 3. The 20 Target Indian Cities
Configured centrally in `config/cities.yaml`:
| City | State | Region | Latitude | Longitude |
| :--- | :--- | :--- | :--- | :--- |
| **Nagpur** | Maharashtra | Central | 21.1458 | 79.0882 |
| **Delhi** | Delhi | North | 28.6139 | 77.2090 |
| **Mumbai** | Maharashtra | West | 19.0760 | 72.8777 |
| **Kolkata** | West Bengal | East | 22.5726 | 88.3639 |
| **Chennai** | Tamil Nadu | South | 13.0827 | 80.2707 |
| **Bengaluru** | Karnataka | South | 12.9716 | 77.5946 |
| **Hyderabad** | Telangana | South | 17.3850 | 78.4867 |
| **Pune** | Maharashtra | West | 18.5204 | 73.8567 |
| **Ahmedabad** | Gujarat | West | 23.0225 | 72.5714 |
| **Jaipur** | Rajasthan | North | 26.9124 | 75.7873 |
| **Lucknow** | Uttar Pradesh | North | 26.8467 | 80.9462 |
| **Kanpur** | Uttar Pradesh | North | 26.4499 | 80.3319 |
| **Patna** | Bihar | East | 25.5941 | 85.1376 |
| **Bhopal** | Madhya Pradesh | Central | 23.2599 | 77.4126 |
| **Indore** | Madhya Pradesh | Central | 22.7196 | 75.8577 |
| **Chandigarh** | Chandigarh | North | 30.7333 | 76.7794 |
| **Surat** | Gujarat | West | 21.1702 | 72.8311 |
| **Visakhapatnam** | Andhra Pradesh | South | 17.6868 | 83.2185 |
| **Ranchi** | Jharkhand | East | 23.3441 | 85.3096 |
| **Guwahati** | Assam | Northeast | 26.1445 | 91.7362 |

---

## 4. Medallion Layer Design

### 4.1 Bronze Layer (Raw Storage)
- **Format:** Unaltered JSON payloads saved directly from Open-Meteo REST endpoints.
- **Partitioning Scheme:** `bronze/year=YYYY/month=MM/day=DD/hour=HH/city={city_name}.json`
- **Metadata Enriched:** Each object is wrapped with ingestion lineage headers (`ingested_at_utc`, `pipeline_version`, `is_backfill`, coordinates).
- **Benefit:** Full auditability. If transformation business logic changes, Bronze can be replayed from scratch.

### 4.2 Silver Layer (Cleansed & Enriched Parquet)
- **Format:** Snappy-compressed Apache Parquet partitioned by `year_month=YYYY-MM`.
- **Cleaning & Standardization Rules:**
  1. **Schema Enforcement:** Strict typing for 23 columns (floating-point concentrations, integer indices).
  2. **Timestamp Normalization:** Converts UTC observation timestamps to Indian Standard Time (`Asia/Kolkata`, UTC+05:30) and isolates `date` and `hour`.
  3. **Range Boundary Clamping:** Clamps relative humidity to `[0.0, 100.0]`, removes negative AQI indices, asserts non-negative wind speed and precipitation.
  4. **Deduplication:** Guarantees unique records on `(city_name, timestamp_utc)`.

### 4.3 Gold Layer (Curated Analytical Models via dbt)
- **`dim_city`**: Conformed city dimension with state, region, and coordinates.
- **`fct_air_quality_hourly`**: Grain: 1 row per city per hour. Joins dimension, air quality indices, and weather measurements, tagging National AQI (NAQI) categories (Good, Satisfactory, Moderate, Poor, Very Poor, Severe).
- **`city_daily_aqi`**: Aggregates daily maximums, minimums, and averages.
- **`worst_hours_by_city`**: Discovers the diurnal peak pollution hours per city via window rankings.
- **`pollution_vs_weather`**: Analyzes the meteorological drivers of smog (wind dispersion vs. thermal inversions).
- **`city_ranking_latest`**: Live leaderboard ranking all 20 cities based on the latest available observation.

---

## 5. Idempotency & Fault Tolerance

```mermaid
sequenceDiagram
    participant Airflow as Airflow Pipeline
    participant MinIO as MinIO Bronze/Silver
    participant Staging as Postgres Staging Table
    participant Silver as silver.silver_air_quality_weather

    Airflow->>MinIO: Ingest raw JSON & Save Silver Parquet
    Airflow->>Staging: Bulk load into temp staging table
    Airflow->>Silver: INSERT ... ON CONFLICT (city_name, timestamp_utc) DO UPDATE
    Note over Silver: If record already exists, values are updated with latest.<br/>No duplicate rows ever created!
    Airflow->>Staging: DROP staging table
```

1. **Deterministic Primary Keys:** `PRIMARY KEY (city_name, timestamp_utc)`.
2. **Re-run Safety:** Re-running any hourly DAG run or overlapping historical backfill will overwrite existing rows without duplicating records or corrupting historical trends.
3. **Resilient HTTP Client:** Exponential backoff with jitter (`tenacity`), retrying 429 and 5xx errors up to 5 times.
4. **Data Quality Gate:** If Great Expectations detects data anomalies, downstream loading is halted and an on-call alert is triggered.
