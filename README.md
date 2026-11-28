# 🇮🇳 Bharat AQI Lakehouse

[![Python 3.11](https://img.shields.io/badge/python-3.11-3776AB.svg?logo=python&logoColor=white)](https://www.python.org/)
[![Apache Airflow](https://img.shields.io/badge/Airflow-2.10.5-017CEE.svg?logo=apache-airflow&logoColor=white)](https://airflow.apache.org/)
[![Apache Spark](https://img.shields.io/badge/PySpark-3.5.4-E25A1C.svg?logo=apache-spark&logoColor=white)](https://spark.apache.org/)
[![dbt Core](https://img.shields.io/badge/dbt--core-1.9.4-FF694B.svg?logo=dbt&logoColor=white)](https://www.getdbt.com/)
[![MinIO S3](https://img.shields.io/badge/MinIO-S3_Compatible-C72C48.svg?logo=minio&logoColor=white)](https://min.io/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-4169E1.svg?logo=postgresql&logoColor=white)](https://www.postgresql.org/)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.42.0-FF4B4B.svg?logo=streamlit&logoColor=white)](https://streamlit.io/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

An end-to-end, enterprise-grade environmental data platform delivering real-time telemetry, automated hourly ETL orchestration, and historical analytics across **20 major Indian municipal hubs**.

Built using a modern **Medallion Lakehouse Architecture** that decouples storage from compute, enforces strict in-pipeline data quality contracts, and guarantees zero-duplication idempotency.

---

## 1. Problem Statement

Air pollution across the Indian subcontinent represents one of the most critical public health, environmental, and economic crises of our time. Rapid industrialization, high-density vehicular transit, seasonal agricultural biomass burning in northern belts, and geographical containment frequently subject millions of citizens to hazardous particulate concentrations.

During winter, meteorological phenomena such as **nocturnal thermal inversions** trap fine particulate matter ($PM_{2.5}$ and $PM_{10}$) along with toxic gases close to the ground, triggering severe Air Quality Index (AQI) spikes (>300–400+ AQI).

### The Data Engineering Challenges:
1. **Fragmented & Disparate Telemetry:** Air chemistry (pollutants) and surface meteorology (wind, rain, temperature) originate from separate APIs and temporal frequencies, requiring synchronized ingestion.
2. **Absence of In-Pipeline Quality Verification:** Environmental IoT and external API feeds are susceptible to dropped packets, null values, and scientific anomalies (e.g., negative wind speeds, impossible humidity levels) that corrupt downstream reporting.
3. **Pipeline Fragility & Duplicate Records:** Without strict idempotency, retrying failed pipeline runs or executing multi-month historical backfills risks introducing massive data duplication into downstream relational databases.
4. **Lack of Storage & Compute Decoupling:** Traditional architectures that dump processed records directly into transactional tables lose raw audit trails, preventing data reprocessing when transformation logic or business requirements evolve.
5. **Delayed Actionable Intelligence:** Decision-makers, urban authorities, and vulnerable populations lack automated, real-time alert mechanisms that proactively detect dangerous diurnal pollution peaks.

---

## 2. Solution: What Bharat AQI Lakehouse Does

**Bharat AQI Lakehouse** addresses these challenges by implementing a scalable, containerized, and automated Lakehouse platform monitoring **20 strategic Indian municipal hubs**:

- **Automated Hourly Ingestion:** Apache Airflow 2.10 orchestrates concurrent REST API extraction for air pollutants ($PM_{2.5}$, $PM_{10}$, $NO_2$, $SO_2$, $CO$, $O_3$, US AQI, European AQI) and atmospheric weather variables (temperature, relative humidity, wind speed, wind direction, rainfall washout).
- **Medallion Lakehouse Architecture:**
  - **Bronze Layer (MinIO S3):** Stores raw, immutable JSON payloads partitioned by year, month, day, hour, and city, preserving a permanent data audit trail.
  - **Silver Layer (MinIO S3 & PostgreSQL):** Apache PySpark cleanses, validates, casts data types, computes dual timestamps (UTC and $IST$, UTC+05:30), and outputs Snappy-compressed Parquet.
  - **Gold Layer (PostgreSQL via dbt Core):** Transforms verified Silver data into a conformed star schema (`dim_city`, `fct_air_quality_hourly`, `city_daily_aqi`, `worst_hours_by_city`, `pollution_vs_weather`, `city_ranking_latest`).
- **In-Pipeline Data Quality Contracts:** Employs **Great Expectations 1.3** checkpoints as a gatekeeper before database upsert, instantly catching invalid ranges, null keys, or unexpected schema alterations.
- **Zero-Duplication Idempotency:** Implements a deterministic staging-table merge pattern (`ON CONFLICT (city_name, timestamp_utc) DO UPDATE`), guaranteeing that pipeline replays and backfills produce identical, clean states.
- **Interactive Analytics Portal:** A Streamlit 1.42 multi-page application delivers national geospatial maps, diurnal smog heatmaps, smooth meteorological spline curves, and pipeline telemetry.
- **Proactive Alerting:** A stateful Telegram Bot monitors severe pollution events (>200 AQI) with a 6-hour rate-limiting suppression cooldown to prevent notification fatigue.

---

## 3. System Architecture

The platform continuously extracts, cleanses, validates, models, and visualizes air quality indices and atmospheric weather variables:

```mermaid
flowchart TD
    subgraph Ingestion["1. Ingestion Layer"]
        API_AQ["Open-Meteo Air Quality API<br/>(PM2.5, PM10, NO2, SO2, CO, O3, AQI)"]
        API_WX["Open-Meteo Weather API<br/>(Temp, Humidity, Wind, Rain)"]
    end

    subgraph Orchestration["2. Orchestration (Apache Airflow 2.10)"]
        DAG_HOURLY["Hourly Dynamic Pipeline<br/>(20 Parallel Mapped Tasks)"]
        DAG_BACKFILL["Historical Backfill Pipeline<br/>(30-Day Resumable Windows)"]
    end

    subgraph Storage["3. Object Store (MinIO S3 Lakehouse)"]
        BRONZE["Bronze Tier: Raw JSON<br/>s3://bharat-aqi-lakehouse/bronze/"]
        SILVER["Silver Tier: Snappy Parquet<br/>s3://bharat-aqi-lakehouse/silver/"]
    end

    subgraph Compute["4. Processing & Quality Engines"]
        SPARK["Apache PySpark 3.5<br/>• Schema Casting & Normalization<br/>• IST & UTC Dual Timestamps<br/>• Physical Boundary Clamping"]
        GX["Great Expectations 1.3<br/>• Contract Assertions Checkpoint<br/>• Compound Key Uniqueness<br/>• Database Audit Logging"]
    end

    subgraph Warehouse["5. Relational Warehouse (PostgreSQL 16)"]
        STG["Staging Table<br/>stg_silver_air_quality_weather"]
        SILVER_TBL["Silver Clean Table<br/>silver.silver_air_quality_weather<br/>(ON CONFLICT DO UPDATE)"]
        
        subgraph DBT["dbt Core (Gold Marts)"]
            DIM["dim_city"]
            FCT["fct_air_quality_hourly"]
            DAILY["city_daily_aqi"]
            HOURLY["worst_hours_by_city"]
            WX["pollution_vs_weather"]
            RANK["city_ranking_latest"]
        end
    end

    subgraph Serving["6. Presentation & Observability"]
        DASH["Streamlit Analytics Portal<br/>• Geospatial Overview Map<br/>• Diurnal Smog Heatmaps<br/>• Weather Impact Visualizer<br/>• Pipeline Telemetry"]
        ALERTS["Telegram Notification Bot<br/>• Threshold Alerts (>200 AQI)<br/>• 6-Hour Cooldown Suppression<br/>• Pipeline Failure Callbacks"]
    end

    Ingestion --> Orchestration
    Orchestration --> BRONZE
    BRONZE --> SPARK
    SPARK --> SILVER
    SILVER --> GX
    GX -- "Quality Validated" --> STG
    STG -- "Idempotent Merge" --> SILVER_TBL
    SILVER_TBL --> DBT
    DBT --> DASH
    SILVER_TBL --> ALERTS
```

---

## 4. Monitored Municipal Hubs

The lakehouse observes 20 strategic municipal centers spanning all Indian geographic zones, configured in `config/cities.yaml`:

| Region | Monitored Municipalities |
| :--- | :--- |
| **North** | Delhi (NCT), Chandigarh, Jaipur, Lucknow, Kanpur |
| **West** | Mumbai, Pune, Ahmedabad, Surat |
| **South** | Bengaluru, Chennai, Hyderabad, Visakhapatnam |
| **East** | Kolkata, Patna, Ranchi |
| **Central** | Nagpur, Bhopal, Indore |
| **Northeast** | Guwahati |

---

## 5. Technology Stack & Design Decisions

| Component | Technology | Version | Architectural Rationale |
| :--- | :--- | :--- | :--- |
| **Orchestrator** | Apache Airflow | `2.10.5` | TaskFlow API with Dynamic Task Mapping (`.expand()`) to execute independent city extractions concurrently. |
| **Storage Layer** | MinIO S3 | `RELEASE.2024` | Lossless raw JSON audit trail in Bronze; Snappy-compressed columnar Parquet in Silver. |
| **Processing Engine** | Apache PySpark | `3.5.4` | Parallel array flattening, schema casting, range boundary clamping, and IST/UTC timestamp generation. |
| **Warehouse** | PostgreSQL | `16-alpine` | ACID-compliant storage with relational indexes and merge upsert capabilities for analytical serving. |
| **Transformations** | dbt Core + dbt-postgres | `1.9.4 / 1.9.0` | Modular SQL transformations, version-controlled DAG lineage, custom schema naming macros, and 21 automated tests. |
| **Data Quality** | Great Expectations | `1.3.0` | In-pipeline quality assertion checkpoints halting downstream ingestion if statistical bounds are violated. |
| **Frontend UI** | Streamlit + Plotly | `1.42.0 / 6.0.0` | Reactive multi-page analytical portal featuring geospatial mapping, diurnal heatmaps, and smooth spline physics curves. |
| **Alert Engine** | Telegram Bot API | `HTTP/REST` | Automated push alerts for severe air pollution events (>200 AQI) with stateful rate-limiting cooldown. |

---

## 6. Medallion Layer Design

### 6.1 Bronze Layer (Raw Storage)
- **Format:** Unaltered JSON payloads received directly from REST endpoints.
- **Partition Layout:** `bronze/year=YYYY/month=MM/day=DD/hour=HH/city={city_name}.json`
- **Lineage Metadata:** Every record is enriched with ingestion lineage attributes (`ingested_at_utc`, `pipeline_version`, coordinates).
- **Design Advantage:** Enables complete historical re-computation if transformation logic evolves.

### 6.2 Silver Layer (Cleansed & Enriched Storage)
- **Format:** Snappy-compressed Apache Parquet partitioned by `year_month=YYYY-MM`.
- **Transformation Pipeline:**
  1. Unpacks nested hourly JSON arrays into discrete tabular observations.
  2. Enforces strict typing across 23 columns (floating concentrations, integer indices).
  3. Converts UTC observation timestamps to Indian Standard Time (`Asia/Kolkata`, UTC+05:30).
  4. Clamps relative humidity to `[0.0, 100.0]` and validates non-negative particulate values.
  5. Eliminates intra-batch duplicates on `(city_name, timestamp_utc)`.

### 6.3 Gold Layer (Dimensional Analytics via dbt)
Structured as a conformed star schema within the PostgreSQL `gold` schema:
- **`dim_city`**: Conformed municipal dimension with geographic coordinates, state, and timezone.
- **`fct_air_quality_hourly`**: Granular fact table (1 row per city per hour) tagged with official CPCB National Air Quality Index (NAQI) categories.
- **`city_daily_aqi`**: Daily rollups computing minimum, maximum, and average pollutant concentrations.
- **`worst_hours_by_city`**: Windowed hourly rankings identifying diurnal smog peaks per municipality.
- **`pollution_vs_weather`**: Aggregated meteorological drivers analyzing particulate dilution across wind and temperature tiers.
- **`city_ranking_latest`**: Live leaderboard ranking all 20 cities based on the latest available observation.

---

## 7. Data Model (Entity-Relationship Diagram)

```mermaid
erDiagram
    dim_city ||--o{ fct_air_quality_hourly : "monitors"
    dim_city {
        int city_id PK
        varchar city_name UK
        varchar state
        varchar region
        numeric latitude
        numeric longitude
        varchar timezone
    }

    fct_air_quality_hourly {
        varchar city_name FK
        timestamp timestamp_utc PK
        timestamp timestamp_ist
        date date
        int hour
        numeric pm2_5
        numeric pm10
        numeric nitrogen_dioxide
        numeric sulphur_dioxide
        numeric carbon_monoxide
        numeric ozone
        int us_aqi
        int european_aqi
        numeric temperature_2m
        numeric relative_humidity_2m
        numeric precipitation
        numeric wind_speed_10m
        numeric wind_direction_10m
        varchar aqi_category
    }

    fct_air_quality_hourly ||--o{ city_daily_aqi : "aggregates"
    city_daily_aqi {
        date date PK
        varchar city_name PK
        numeric avg_aqi
        int max_aqi
        int min_aqi
        numeric avg_pm2_5
        numeric avg_pm10
        varchar aqi_category
    }

    fct_air_quality_hourly ||--o{ worst_hours_by_city : "profiles"
    worst_hours_by_city {
        varchar city_name PK
        int hour_of_day PK
        numeric avg_aqi
        numeric avg_pm2_5
        int rank_worst_hour
        boolean is_peak_pollution_hour
    }

    quality_checkpoint_runs {
        int id PK
        timestamp run_timestamp
        int records_evaluated
        int tests_failed
        varchar status
        text failure_summary
    }

    alert_history {
        int alert_id PK
        varchar city_name
        int aqi
        varchar category
        timestamp alert_timestamp
    }
```

---

## 8. Reliability & Data Contracts

### 8.1 Idempotency Guarantee
The pipeline uses a deterministic staging-table merge pattern to prevent duplicate insertions:
```sql
INSERT INTO silver.silver_air_quality_weather (...)
SELECT ... FROM stg_silver_air_quality_weather
ON CONFLICT (city_name, timestamp_utc)
DO UPDATE SET
    pm2_5 = EXCLUDED.pm2_5,
    pm10 = EXCLUDED.pm10,
    us_aqi = EXCLUDED.us_aqi,
    temperature_2m = EXCLUDED.temperature_2m,
    relative_humidity_2m = EXCLUDED.relative_humidity_2m,
    precipitation = EXCLUDED.precipitation,
    wind_speed_10m = EXCLUDED.wind_speed_10m,
    ingestion_timestamp = CURRENT_TIMESTAMP;
```
Whether a DAG run executes once or is replayed multiple times, the final state of the warehouse remains identical.

### 8.2 In-Pipeline Quality Gate (Great Expectations)
Before loading Silver data into PostgreSQL, `src/quality/ge_checkpoint.py` validates the dataset against strict assertions:
- `expect_column_values_to_not_be_null`: Asserts non-null values for primary keys.
- `expect_column_values_to_be_in_set`: Asserts `city_name` strictly belongs to the 20 approved cities.
- `expect_compound_columns_to_be_unique`: Enforces uniqueness on `(city_name, timestamp_utc)`.
- `expect_column_values_to_be_between`: Validates scientific physical bounds (AQI `[0, 500]`, Humidity `[0, 100]`, Temp `[-20, 60]`).

Every validation execution is audited in `quality.checkpoint_runs`.

### 8.3 Automated dbt Tests
21 schema and singular SQL tests execute on every transformation run:
- Standard constraints: `unique`, `not_null`, `relationships`, `accepted_values`.
- Custom singular SQL tests:
  - `assert_no_negative_aqi.sql`
  - `assert_humidity_percentage_range.sql`

---

## 9. Streamlit Analytics Portal

The interactive dashboard (`http://localhost:8501`) provides 6 analytical modules:

1. **National Overview Map:** Interactive geospatial visualization of all 20 cities with AQI-proportional markers and an interactive City Inspector with analog gauge meters.
2. **City Trend Explorer:** Dual-axis time-series explorer with rolling 24-hour averages, fine vs. coarse particulate plots, and meteorological overlays.
3. **Worst Hours Diurnal Heatmap:** 24-hour diurnal matrix exposing rush-hour traffic emissions and nocturnal thermal inversion peaks.
4. **Weather Impact Visualizer:** Smooth spline area curves and interactive tabs analyzing wind dispersion, temperature inversion, rainfall washout, and relative humidity.
5. **City Leaderboard:** Real-time ranking from most polluted to cleanest with regional breakdowns and CSV export capabilities.
6. **Pipeline Telemetry:** Medallion storage volumetrics, Great Expectations execution logs, and Telegram alerting audit records.

---

## 10. Project Structure

```
bharat-aqi-lakehouse/
├── config/
│   └── cities.yaml               # 20 Indian cities metadata (lat, lon, state, region)
├── dags/
│   ├── aqi_hourly_pipeline.py    # Hourly ingestion DAG with Dynamic Task Mapping
│   └── aqi_historical_backfill.py# Resumable 30-day chunked historical backfill DAG
├── dashboard/
│   ├── app.py                    # Main Streamlit executive portal
│   ├── utils.py                  # Database connection pool & CPCB NAQI helpers
│   └── pages/                    # 6 dedicated analytical pages
├── dbt_project/
│   ├── dbt_project.yml           # dbt project configuration
│   ├── models/gold/              # 6 dimensional & analytical Gold models
│   └── tests/                    # Custom singular data tests
├── docker/
│   ├── Dockerfile.airflow        # Airflow image with Spark, dbt, Great Expectations
│   ├── Dockerfile.streamlit      # Streamlit production container
│   └── init-db.sh                # PostgreSQL database & schema initialization
├── docs/
│   └── ARCHITECTURE.md           # Comprehensive architectural technical specification
├── src/
│   ├── alerts/telegram_bot.py    # Telegram alerting engine with 6h cooldown
│   ├── ingestion/                # Open-Meteo REST API client & bronze fetcher
│   ├── quality/ge_checkpoint.py  # Great Expectations checkpoint runner
│   ├── transform/                # PySpark silver normalization & Postgres upsert
│   └── utils/                    # S3, DB, logging, and configuration utilities
├── tests/                        # 12 automated pytest unit tests
├── docker-compose.yml            # Complete containerized multi-service mesh
├── Makefile                      # Standard CLI operations
└── requirements.txt              # Pinned production dependencies
```

---

## 11. Getting Started

### 11.1 Prerequisites
- Docker Engine & Docker Compose (`v2.20+`)
- Git

### 11.2 Quickstart
```bash
# 1. Clone repository
git clone https://github.com/Shantanu7171/Bharat-AQI-Lakehouse.git
cd Bharat-AQI-Lakehouse

# 2. Configure environment
cp .env.example .env

# 3. Spin up all services
docker compose up -d --build
# (or: make up)

# 4. Trigger historical backfill to populate multi-month data
docker compose exec airflow-scheduler airflow dags trigger aqi_historical_backfill
# (or: make backfill)
```

### 11.3 Service Endpoints & Ports
| Service | Endpoint | Port | Credentials |
| :--- | :--- | :--- | :--- |
| **Streamlit Dashboard** | [http://localhost:8501](http://localhost:8501) | `8501` | *Public Access* |
| **Airflow Web UI** | [http://localhost:8080](http://localhost:8080) | `8080` | `admin` / `admin` |
| **MinIO Console** | [http://localhost:9001](http://localhost:9001) | `9001` | `minioadmin` / `minioadmin` |
| **MinIO S3 API** | [http://localhost:9000](http://localhost:9000) | `9000` | `minioadmin` / `minioadmin` |
| **PostgreSQL Warehouse** | `localhost:5432` / `localhost:5433` | `5432, 5433` | `postgres` / `postgres` |

---

## 12. Operational Makefile Commands

```bash
make up          # Build and launch all Docker containers in background
make down        # Gracefully stop all containers
make restart     # Restart container services
make logs        # Tail Docker container logs
make backfill    # Trigger Airflow historical backfill DAG
make test        # Run automated pytest unit test suite inside container
make lint        # Run ruff and black code quality checks
make dbt-run     # Execute dbt Gold model transformations
make dbt-test    # Run all 21 dbt schema and singular data tests
make dbt-docs    # Generate and serve dbt interactive documentation
make reset       # Clean reset: wipe containers, networks, and named volumes
```

---

## 13. Architectural Decisions & Trade-Offs

- **Decoupled Compute & Storage:** Persisting raw JSON in MinIO (Bronze) ensures an immutable audit trail. If transformation rules or AQI calculations change, historical data can be re-processed from Bronze without re-querying external APIs.
- **S3A + PySpark over Single-Node Pandas:** Backfilling 20 cities over a multi-month period produces millions of measurements. PySpark processes parallel array flattening and schema casting across distributed partitions without memory constraints.
- **Merge Upsert vs. Append-Only:** Coupled deterministic primary keys `(city_name, timestamp_utc)` with an atomic `ON CONFLICT DO UPDATE` merge staging pattern, ensuring full idempotency on pipeline replays.
- **Scaling Considerations:** To scale from 20 cities to thousands of IoT sensor streams, the hourly batch ingestion can be adapted into an event-driven streaming pipeline via Kafka / Redpanda and Spark Structured Streaming, writing to Iceberg / Delta Lake tables.

---

## 14. License

Distributed under the MIT License. See [LICENSE](LICENSE) for more information.
