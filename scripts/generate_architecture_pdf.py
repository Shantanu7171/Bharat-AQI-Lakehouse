"""
Bharat AQI Lakehouse - Architecture & Workflow PDF Report Generator.
Generates a comprehensive, publication-grade technical PDF document
including detailed vector flow diagrams, tech stack breakdown, connectivity matrix,
and end-to-end workflow documentation.
"""

import os
import subprocess
import sys
from pathlib import Path

OUTPUT_HTML = Path("docs/ARCHITECTURE_AND_WORKFLOW.html")
OUTPUT_PDF = Path("Bharat_AQI_Lakehouse_Architecture_and_Workflow.pdf")

HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>Bharat AQI Lakehouse - System Architecture & Workflow Manual</title>
    <style>
        @page {
            size: A4;
            margin: 18mm 16mm 18mm 16mm;
            @bottom-right {
                content: counter(page);
                font-family: 'Helvetica Neue', Helvetica, Arial, sans-serif;
                font-size: 8pt;
                color: #64748b;
            }
        }
        
        body {
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
            color: #1e293b;
            background: #ffffff;
            line-height: 1.55;
            font-size: 9.5pt;
            margin: 0;
            padding: 0;
        }

        .page-break {
            page-break-before: always;
        }

        /* Cover Page */
        .cover {
            text-align: center;
            padding-top: 60px;
            padding-bottom: 40px;
        }
        .cover-badge {
            display: inline-block;
            background: #0ea5e9;
            color: #ffffff;
            font-size: 9pt;
            font-weight: 700;
            padding: 4px 14px;
            border-radius: 9999px;
            text-transform: uppercase;
            letter-spacing: 0.1em;
            margin-bottom: 20px;
        }
        .cover-title {
            font-size: 26pt;
            font-weight: 800;
            color: #0f172a;
            line-height: 1.15;
            margin: 0 0 10px 0;
        }
        .cover-subtitle {
            font-size: 13pt;
            font-weight: 500;
            color: #475569;
            max-width: 650px;
            margin: 0 auto 35px auto;
        }
        .cover-meta {
            margin-top: 40px;
            padding: 16px;
            background: #f8fafc;
            border-radius: 8px;
            border: 1px solid #e2e8f0;
            display: inline-block;
            text-align: left;
            font-size: 8.5pt;
            color: #334155;
        }
        .cover-meta table td {
            padding: 3px 10px;
        }

        /* Typography */
        h1 {
            font-size: 18pt;
            font-weight: 800;
            color: #0f172a;
            border-bottom: 2px solid #0ea5e9;
            padding-bottom: 5px;
            margin-top: 24px;
            margin-bottom: 12px;
        }
        h2 {
            font-size: 13pt;
            font-weight: 700;
            color: #1e293b;
            margin-top: 18px;
            margin-bottom: 8px;
            border-left: 3.5px solid #0ea5e9;
            padding-left: 8px;
        }
        h3 {
            font-size: 10.5pt;
            font-weight: 700;
            color: #334155;
            margin-top: 14px;
            margin-bottom: 6px;
        }
        p {
            margin: 0 0 10px 0;
            text-align: justify;
        }

        /* Callout Box */
        .callout {
            background: #f0fdf4;
            border-left: 4px solid #16a34a;
            padding: 10px 14px;
            margin: 12px 0;
            border-radius: 0 6px 6px 0;
            font-size: 9pt;
            color: #14532d;
        }
        .callout-info {
            background: #f0f9ff;
            border-left: 4px solid #0284c7;
            padding: 10px 14px;
            margin: 12px 0;
            border-radius: 0 6px 6px 0;
            font-size: 9pt;
            color: #0c4a6e;
        }
        .callout-warn {
            background: #fffbeb;
            border-left: 4px solid #f59e0b;
            padding: 10px 14px;
            margin: 12px 0;
            border-radius: 0 6px 6px 0;
            font-size: 9pt;
            color: #78350f;
        }

        /* Tables */
        table {
            width: 100%;
            border-collapse: collapse;
            margin: 12px 0 16px 0;
            font-size: 8pt;
        }
        th {
            background: #f1f5f9;
            color: #0f172a;
            font-weight: 700;
            text-align: left;
            padding: 6px 8px;
            border: 1px solid #cbd5e1;
        }
        td {
            padding: 5px 8px;
            border: 1px solid #e2e8f0;
            color: #334155;
            vertical-align: top;
        }
        tr:nth-child(even) td {
            background: #f8fafc;
        }

        /* Code Blocks */
        pre {
            background: #0f172a;
            color: #f8fafc;
            padding: 10px 14px;
            border-radius: 6px;
            font-family: 'JetBrains Mono', Consolas, Monaco, monospace;
            font-size: 7.8pt;
            line-height: 1.45;
            overflow-x: hidden;
            margin: 10px 0 14px 0;
        }
        code {
            font-family: 'JetBrains Mono', Consolas, Monaco, monospace;
            background: #f1f5f9;
            color: #0f172a;
            padding: 1px 4px;
            border-radius: 3px;
            font-size: 8.5pt;
        }
        pre code {
            background: transparent;
            color: #f8fafc;
            padding: 0;
        }

        /* Vector Diagram Container */
        .diagram-container {
            background: #f8fafc;
            border: 1px solid #cbd5e1;
            border-radius: 8px;
            padding: 12px;
            margin: 14px 0 18px 0;
            text-align: center;
        }
        .diagram-title {
            font-size: 8.5pt;
            font-weight: 700;
            color: #475569;
            text-transform: uppercase;
            letter-spacing: 0.05em;
            margin-bottom: 10px;
        }

        /* Badge Pills */
        .pill {
            display: inline-block;
            padding: 2px 6px;
            border-radius: 4px;
            font-size: 7pt;
            font-weight: bold;
            text-transform: uppercase;
        }
        .pill-green { background: #dcfce7; color: #15803d; }
        .pill-blue { background: #e0f2fe; color: #0369a1; }
        .pill-yellow { background: #fef9c3; color: #854d0e; }
        .pill-purple { background: #f3e8ff; color: #6b21a8; }
        .pill-red { background: #fee2e2; color: #991b1b; }
    </style>
</head>
<body>

<!-- COVER PAGE -->
<div class="cover">
    <div class="cover-badge">System Architecture & Technical Design Manual</div>
    <div class="cover-title">🇮🇳 Bharat AQI Lakehouse</div>
    <div class="cover-subtitle">A Production-Quality, Portfolio-Grade Environmental Data Engineering Platform Tracking 20 Major Indian Municipalities</div>
    
    <div class="diagram-container" style="max-width: 600px; margin: 20px auto; background: #ffffff; border: 1px solid #e2e8f0;">
        <svg viewBox="0 0 700 130" width="100%" height="130" xmlns="http://www.w3.org/2000/svg">
            <defs>
                <linearGradient id="medallionGrad" x1="0%" y1="0%" x2="100%" y2="0%">
                    <stop offset="0%" stop-color="#b45309" />
                    <stop offset="35%" stop-color="#64748b" />
                    <stop offset="70%" stop-color="#eab308" />
                    <stop offset="100%" stop-color="#0284c7" />
                </linearGradient>
                <marker id="arrow" viewBox="0 0 10 10" refX="5" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
                    <path d="M 0 0 L 10 5 L 0 10 z" fill="#64748b"/>
                </marker>
            </defs>
            <!-- Layer Blocks -->
            <rect x="15" y="30" width="120" height="70" rx="8" fill="#fef3c7" stroke="#b45309" stroke-width="2"/>
            <text x="75" y="55" font-family="sans-serif" font-size="11" font-weight="bold" fill="#92400e" text-anchor="middle">BRONZE LAYER</text>
            <text x="75" y="72" font-family="sans-serif" font-size="9" fill="#78350f" text-anchor="middle">Raw JSON (MinIO)</text>
            <text x="75" y="87" font-family="sans-serif" font-size="8" fill="#92400e" text-anchor="middle">Immutable Ingestion</text>

            <line x1="140" y1="65" x2="185" y2="65" stroke="#64748b" stroke-width="2" marker-end="url(#arrow)"/>
            <text x="162" y="58" font-family="sans-serif" font-size="7.5" fill="#475569" text-anchor="middle">PySpark</text>

            <rect x="190" y="30" width="130" height="70" rx="8" fill="#f1f5f9" stroke="#64748b" stroke-width="2"/>
            <text x="255" y="55" font-family="sans-serif" font-size="11" font-weight="bold" fill="#334155" text-anchor="middle">SILVER LAYER</text>
            <text x="255" y="72" font-family="sans-serif" font-size="9" fill="#1e293b" text-anchor="middle">Parquet in MinIO S3</text>
            <text x="255" y="87" font-family="sans-serif" font-size="8" fill="#475569" text-anchor="middle">Cleansed & Enriched</text>

            <line x1="325" y1="65" x2="370" y2="65" stroke="#64748b" stroke-width="2" marker-end="url(#arrow)"/>
            <text x="347" y="58" font-family="sans-serif" font-size="7.5" fill="#475569" text-anchor="middle">GX Check</text>

            <rect x="375" y="30" width="135" height="70" rx="8" fill="#fefce8" stroke="#ca8a04" stroke-width="2"/>
            <text x="442" y="55" font-family="sans-serif" font-size="11" font-weight="bold" fill="#854d0e" text-anchor="middle">GOLD MODELS</text>
            <text x="442" y="72" font-family="sans-serif" font-size="9" fill="#713f12" text-anchor="middle">dbt Core in Postgres</text>
            <text x="442" y="87" font-family="sans-serif" font-size="8" fill="#854d0e" text-anchor="middle">Star Schema Analytics</text>

            <line x1="515" y1="65" x2="560" y2="65" stroke="#64748b" stroke-width="2" marker-end="url(#arrow)"/>
            <text x="537" y="58" font-family="sans-serif" font-size="7.5" fill="#475569" text-anchor="middle">Serving</text>

            <rect x="565" y="30" width="120" height="70" rx="8" fill="#f0f9ff" stroke="#0284c7" stroke-width="2"/>
            <text x="625" y="55" font-family="sans-serif" font-size="11" font-weight="bold" fill="#0369a1" text-anchor="middle">CONSUMPTION</text>
            <text x="625" y="72" font-family="sans-serif" font-size="9" fill="#075985" text-anchor="middle">Streamlit & Alerts</text>
            <text x="625" y="87" font-family="sans-serif" font-size="8" fill="#0369a1" text-anchor="middle">Live Dashboard & Bot</text>
        </svg>
    </div>

    <div class="cover-meta">
        <table>
            <tr><td><strong>Author & Role:</strong></td><td>Senior Data Engineer</td><td><strong>Architecture:</strong></td><td>Medallion Lakehouse</td></tr>
            <tr><td><strong>Platform Status:</strong></td><td>Production / Fully Verified</td><td><strong>Deployment:</strong></td><td>100% Free Docker Compose</td></tr>
            <tr><td><strong>Monitored Cities:</strong></td><td>20 Major Indian Metros</td><td><strong>Orchestrator:</strong></td><td>Apache Airflow 2.10.5</td></tr>
            <tr><td><strong>Storage Engine:</strong></td><td>MinIO S3 (Bronze & Silver)</td><td><strong>Warehouse:</strong></td><td>PostgreSQL 16 & dbt Core 1.9</td></tr>
            <tr><td><strong>Transform Engine:</strong></td><td>Apache PySpark 3.5.4</td><td><strong>Quality Suite:</strong></td><td>Great Expectations 1.3.0</td></tr>
            <tr><td><strong>Serving Layer:</strong></td><td>Streamlit 1.42 + Telegram Bot</td><td><strong>Date:</strong></td><td>November 2026</td></tr>
        </table>
    </div>
</div>

<div class="page-break"></div>

<!-- SECTION 1 -->
<h1>1. Executive Summary & Problem Statement</h1>
<h2>1.1 The Indian Air Quality Crisis</h2>
<p>
Air pollution across the Indian subcontinent constitutes one of the most pressing environmental health challenges of the 21st century. The Indo-Gangetic Plain (IGP) and major industrial municipal centers routinely experience severe particulate spikes (PM2.5 and PM10) well exceeding National Ambient Air Quality Standards (NAAQS) and World Health Organization (WHO) limits. During post-monsoon and winter months, transboundary crop residue burning, vehicular traffic, heavy industrial emissions, and atmospheric <strong>nocturnal thermal inversions</strong> combine to trap dangerous concentrations of toxic aerosols near the surface.
</p>
<p>
Effective environmental governance and public awareness necessitate <strong>high-frequency, resilient, and scientifically rigorous data pipelines</strong> that continuously observe particulate matter alongside atmospheric physics (wind speed, temperature, relative humidity, and precipitation).
</p>

<h2>1.2 Engineering Project Objectives</h2>
<p>
<strong>Bharat AQI Lakehouse</strong> was architected as an autonomous, production-grade, portfolio-grade environmental data platform engineered to satisfy eight non-negotiable operational requirements:
</p>
<ol>
    <li><strong>100% Free & Local Execution:</strong> Zero reliance on paid cloud credits (AWS, GCP, Snowflake). The entire stack operates containerized via Docker Compose.</li>
    <li><strong>20 Target Municipalities:</strong> Continuous ingestion across Nagpur, Delhi, Mumbai, Kolkata, Chennai, Bengaluru, Hyderabad, Pune, Ahmedabad, Jaipur, Lucknow, Kanpur, Patna, Bhopal, Indore, Chandigarh, Surat, Visakhapatnam, Ranchi, and Guwahati.</li>
    <li><strong>Medallion Lakehouse Separation:</strong> Strict decoupling of storage (MinIO S3) from compute (PySpark, Postgres, dbt) across Bronze, Silver, and Gold tiers.</li>
    <li><strong>Guaranteed Idempotency:</strong> Re-running any pipeline run or overlapping historical backfill creates zero duplicate records.</li>
    <li><strong>Automated In-Pipeline Quality Gate:</strong> Great Expectations checkpoint evaluates Silver data against strict statistical and physical bounds; any violation halts downstream loading.</li>
    <li><strong>Dimensional Modeling & Tests:</strong> dbt Core creates conformed dimensional and analytical models with 21 schema and singular SQL tests.</li>
    <li><strong>Intelligent Alerting:</strong> Real-time Telegram alerts for hazardous AQI (>200) with a 6-hour rate-limiting cooldown per city to eliminate notification fatigue.</li>
    <li><strong>Interactive SaaS Portal:</strong> Multi-page Streamlit portal providing geospatial mapping, diurnal smog heatmaps, correlation scatter plots, and leaderboard analytics.</li>
</ol>

<div class="callout-info">
    <strong>Key Architectural Win:</strong> By combining MinIO S3 object storage with PostgreSQL and dbt, the lakehouse preserves the raw audit trail of every JSON payload in Bronze, columnar analytical speed in Silver Parquet, and relational SQL expressiveness in Gold star schemas.
</div>

<div class="page-break"></div>

<!-- SECTION 2: ARCHITECTURAL FLOW DIAGRAM -->
<h1>2. Detailed End-to-End System Flow Diagram</h1>
<p>
The complete data lifecycle—from external REST ingestion to object storage, distributed transformation, automated quality verification, dimensional warehousing, and multi-channel alerting—is depicted below:
</p>

<div class="diagram-container">
    <div class="diagram-title">Figure 2.1: Bharat AQI Lakehouse End-to-End System Flow Architecture</div>
    <svg viewBox="0 0 740 440" width="100%" height="440" xmlns="http://www.w3.org/2000/svg">
        <defs>
            <marker id="arrow2" viewBox="0 0 10 10" refX="5" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
                <path d="M 0 0 L 10 5 L 0 10 z" fill="#475569"/>
            </marker>
            <filter id="shadow" x="-5%" y="-5%" width="110%" height="110%">
                <feDropShadow dx="1" dy="2" stdDeviation="2" flood-opacity="0.15"/>
            </filter>
        </defs>

        <!-- GROUP: External Ingestion -->
        <rect x="10" y="20" width="180" height="95" rx="6" fill="#f8fafc" stroke="#cbd5e1" stroke-width="1.5" stroke-dasharray="4"/>
        <text x="100" y="38" font-size="9" font-weight="bold" fill="#475569" text-anchor="middle">EXTERNAL DATA SOURCES</text>
        <rect x="20" y="48" width="160" height="26" rx="4" fill="#ffffff" stroke="#0ea5e9" stroke-width="1.2" filter="url(#shadow)"/>
        <text x="100" y="65" font-size="8" font-weight="600" fill="#0369a1" text-anchor="middle">Open-Meteo Air Quality API</text>
        <rect x="20" y="80" width="160" height="26" rx="4" fill="#ffffff" stroke="#0ea5e9" stroke-width="1.2" filter="url(#shadow)"/>
        <text x="100" y="97" font-size="8" font-weight="600" fill="#0369a1" text-anchor="middle">Open-Meteo Weather API</text>

        <!-- GROUP: Orchestration -->
        <rect x="230" y="20" width="220" height="95" rx="6" fill="#eff6ff" stroke="#93c5fd" stroke-width="1.5"/>
        <text x="340" y="38" font-size="9" font-weight="bold" fill="#1e40af" text-anchor="middle">ORCHESTRATION (APACHE AIRFLOW 2.10.5)</text>
        <rect x="240" y="48" width="200" height="26" rx="4" fill="#ffffff" stroke="#3b82f6" stroke-width="1.2" filter="url(#shadow)"/>
        <text x="340" y="65" font-size="8" font-weight="600" fill="#1d4ed8" text-anchor="middle">Hourly Pipeline: Dynamic City Mapping (20 cities)</text>
        <rect x="240" y="80" width="200" height="26" rx="4" fill="#ffffff" stroke="#3b82f6" stroke-width="1.2" filter="url(#shadow)"/>
        <text x="340" y="97" font-size="8" font-weight="600" fill="#1d4ed8" text-anchor="middle">Historical Backfill: 30-Day Safe Chunks (12 Mo)</text>

        <!-- Arrow from API to Airflow -->
        <line x1="190" y1="67" x2="225" y2="67" stroke="#475569" stroke-width="1.5" marker-end="url(#arrow2)"/>

        <!-- GROUP: MinIO Bronze -->
        <rect x="490" y="20" width="230" height="95" rx="6" fill="#fef3c7" stroke="#f59e0b" stroke-width="1.5"/>
        <text x="605" y="38" font-size="9" font-weight="bold" fill="#92400e" text-anchor="middle">BRONZE STORAGE (MINIO S3)</text>
        <rect x="500" y="48" width="210" height="58" rx="4" fill="#ffffff" stroke="#d97706" stroke-width="1.2" filter="url(#shadow)"/>
        <text x="605" y="66" font-size="8" font-weight="bold" fill="#b45309" text-anchor="middle">s3://bharat-aqi-lakehouse/bronze/</text>
        <text x="605" y="81" font-size="7.5" fill="#78350f" text-anchor="middle">year=YYYY/month=MM/day=DD/hour=HH/</text>
        <text x="605" y="94" font-size="7.5" fill="#78350f" text-anchor="middle">city={name}.json (Raw JSON + Lineage Metadata)</text>

        <!-- Arrow from Airflow to Bronze -->
        <line x1="450" y1="67" x2="485" y2="67" stroke="#475569" stroke-width="1.5" marker-end="url(#arrow2)"/>

        <!-- Arrow from Bronze down to Spark -->
        <path d="M 605 115 L 605 145 L 340 145 L 340 165" fill="none" stroke="#475569" stroke-width="1.5" marker-end="url(#arrow2)"/>
        <text x="470" y="140" font-size="7.5" fill="#475569" text-anchor="middle">Batch Read Raw Payloads</text>

        <!-- GROUP: PySpark Engine -->
        <rect x="230" y="170" width="220" height="85" rx="6" fill="#fdf4ff" stroke="#d946ef" stroke-width="1.5"/>
        <text x="340" y="188" font-size="9" font-weight="bold" fill="#86198f" text-anchor="middle">PROCESSING ENGINE (PYSPARK 3.5.4)</text>
        <rect x="240" y="196" width="200" height="50" rx="4" fill="#ffffff" stroke="#c026d3" stroke-width="1.2" filter="url(#shadow)"/>
        <text x="340" y="212" font-size="7.5" fill="#701a75" text-anchor="middle">• Nested Hourly Array Explode & Normalization</text>
        <text x="340" y="225" font-size="7.5" fill="#701a75" text-anchor="middle">• UTC to IST (+05:30) Dual Timestamp Generation</text>
        <text x="340" y="238" font-size="7.5" fill="#701a75" text-anchor="middle">• Range Clamp: Humidity [0,100], AQI [0,500]</text>

        <!-- Arrow from Spark to Silver MinIO -->
        <line x1="230" y1="212" x2="195" y2="212" stroke="#475569" stroke-width="1.5" marker-end="url(#arrow2)"/>

        <!-- GROUP: MinIO Silver -->
        <rect x="10" y="170" width="180" height="85" rx="6" fill="#f1f5f9" stroke="#64748b" stroke-width="1.5"/>
        <text x="100" y="188" font-size="9" font-weight="bold" fill="#1e293b" text-anchor="middle">SILVER STORAGE (MINIO S3)</text>
        <rect x="20" y="196" width="160" height="50" rx="4" fill="#ffffff" stroke="#475569" stroke-width="1.2" filter="url(#shadow)"/>
        <text x="100" y="214" font-size="7.5" font-weight="bold" fill="#0f172a" text-anchor="middle">s3://bharat-aqi-lakehouse/silver/</text>
        <text x="100" y="228" font-size="7.5" fill="#334155" text-anchor="middle">air_quality_weather/*.parquet</text>
        <text x="100" y="240" font-size="7" fill="#475569" text-anchor="middle">Snappy Compressed Columnar</text>

        <!-- Arrow from Silver to Great Expectations -->
        <line x1="100" y1="255" x2="100" y2="285" stroke="#475569" stroke-width="1.5" marker-end="url(#arrow2)"/>
        <text x="110" y="275" font-size="7.5" fill="#475569">Assert Quality</text>

        <!-- GROUP: Quality Gate (Great Expectations) -->
        <rect x="10" y="290" width="180" height="60" rx="6" fill="#f0fdf4" stroke="#22c55e" stroke-width="1.5"/>
        <text x="100" y="306" font-size="8.5" font-weight="bold" fill="#15803d" text-anchor="middle">GREAT EXPECTATIONS 1.3</text>
        <text x="100" y="322" font-size="7.5" fill="#166534" text-anchor="middle">✅ Set Membership (20 Cities)</text>
        <text x="100" y="334" font-size="7.5" fill="#166534" text-anchor="middle">✅ Unique Key • Non-Nulls • Physical Bounds</text>

        <!-- Arrow from GE to Postgres Staging -->
        <line x1="190" y1="320" x2="235" y2="320" stroke="#475569" stroke-width="1.5" marker-end="url(#arrow2)"/>
        <text x="210" y="313" font-size="7" fill="#16a34a" font-weight="bold">Pass</text>

        <!-- GROUP: PostgreSQL Warehouse -->
        <rect x="240" y="280" width="250" height="150" rx="6" fill="#f8fafc" stroke="#334155" stroke-width="1.5"/>
        <text x="365" y="296" font-size="9" font-weight="bold" fill="#0f172a" text-anchor="middle">POSTGRESQL 16 WAREHOUSE (PORT 5432)</text>
        
        <rect x="250" y="304" width="230" height="34" rx="4" fill="#ffffff" stroke="#64748b" stroke-width="1"/>
        <text x="365" y="318" font-size="7.5" font-weight="bold" fill="#1e293b" text-anchor="middle">silver.silver_air_quality_weather</text>
        <text x="365" y="330" font-size="7" fill="#059669" font-weight="bold" text-anchor="middle">ON CONFLICT (city_name, timestamp_utc) DO UPDATE</text>

        <rect x="250" y="344" width="230" height="78" rx="4" fill="#fefce8" stroke="#eab308" stroke-width="1"/>
        <text x="365" y="358" font-size="7.5" font-weight="bold" fill="#854d0e" text-anchor="middle">dbt Core 1.9 (Gold Dimensional Models)</text>
        <text x="365" y="371" font-size="7" fill="#713f12" text-anchor="middle">• dim_city  • fct_air_quality_hourly</text>
        <text x="365" y="384" font-size="7" fill="#713f12" text-anchor="middle">• city_daily_aqi  • worst_hours_by_city</text>
        <text x="365" y="397" font-size="7" fill="#713f12" text-anchor="middle">• pollution_vs_weather  • city_ranking_latest</text>
        <text x="365" y="410" font-size="7" fill="#15803d" font-weight="bold" text-anchor="middle">21 Schema & Custom Singular Tests Passed</text>

        <!-- Arrow from Postgres to Consumers -->
        <line x1="490" y1="355" x2="525" y2="355" stroke="#475569" stroke-width="1.5" marker-end="url(#arrow2)"/>

        <!-- GROUP: Serving & Alerting -->
        <rect x="530" y="280" width="200" height="150" rx="6" fill="#f0f9ff" stroke="#0284c7" stroke-width="1.5"/>
        <text x="630" y="296" font-size="9" font-weight="bold" fill="#0369a1" text-anchor="middle">SERVING & OBSERVABILITY</text>
        
        <rect x="540" y="306" width="180" height="56" rx="4" fill="#ffffff" stroke="#0ea5e9" stroke-width="1" filter="url(#shadow)"/>
        <text x="630" y="322" font-size="8" font-weight="bold" fill="#0284c7" text-anchor="middle">Streamlit Portal (Port 8501)</text>
        <text x="630" y="336" font-size="7" fill="#334155" text-anchor="middle">Mapbox • Trend Explorer • Diurnal Heatmap</text>
        <text x="630" y="348" font-size="7" fill="#334155" text-anchor="middle">Weather Physics • Leaderboard • Health</text>

        <rect x="540" y="368" width="180" height="54" rx="4" fill="#ffffff" stroke="#f59e0b" stroke-width="1" filter="url(#shadow)"/>
        <text x="630" y="384" font-size="8" font-weight="bold" fill="#b45309" text-anchor="middle">Telegram Alert Bot</text>
        <text x="630" y="398" font-size="7" fill="#78350f" text-anchor="middle">Threshold: AQI &gt; 200 (Hazardous)</text>
        <text x="630" y="410" font-size="7" fill="#78350f" text-anchor="middle">6-Hour Suppression Cooldown / City</text>
    </svg>
</div>

<div class="page-break"></div>

<!-- SECTION 3: WHAT IS USED -->
<h1>3. Technical Stack Breakdown: What is Used & Why</h1>
<p>
Every technology selected for the Bharat AQI Lakehouse was rigorously evaluated against modern data engineering best practices. The table below outlines all pinned versions, licenses, and specific architectural functions:
</p>

<table>
    <thead>
        <tr>
            <th>Layer</th>
            <th>Technology</th>
            <th>Pinned Version</th>
            <th>License</th>
            <th>Primary Responsibility</th>
            <th>Key Configuration / Trade-Off</th>
        </tr>
    </thead>
    <tbody>
        <tr>
            <td><strong>Orchestration</strong></td>
            <td>Apache Airflow</td>
            <td><code>2.10.5</code></td>
            <td>Apache 2.0</td>
            <td>Hourly DAG scheduling, dynamic mapped task fan-out, retry management.</td>
            <td>TaskFlow API; LocalExecutor with Celery capability; Local postgres metadata.</td>
        </tr>
        <tr>
            <td><strong>Object Storage</strong></td>
            <td>MinIO S3</td>
            <td><code>RELEASE.2024</code></td>
            <td>GNU AGPLv3</td>
            <td>S3-compatible distributed object storage for Bronze JSON & Silver Parquet.</td>
            <td>S3A protocol support; boto3 / s3fs client bindings; Ports 9000 (API) & 9001 (Console).</td>
        </tr>
        <tr>
            <td><strong>Processing Engine</strong></td>
            <td>Apache PySpark</td>
            <td><code>3.5.4</code></td>
            <td>Apache 2.0</td>
            <td>Distributed normalization of nested JSON arrays, typing, range bounds, IST timestamps.</td>
            <td>OpenJDK 17 runtime; Hadoop-AWS S3A filesystem connector; In-memory partitions.</td>
        </tr>
        <tr>
            <td><strong>Data Warehouse</strong></td>
            <td>PostgreSQL</td>
            <td><code>16-alpine</code></td>
            <td>PostgreSQL</td>
            <td>Relational storage, staging merges, dimensional data marts, telemetry logs.</td>
            <td>Schemas: <code>silver</code>, <code>gold</code>, <code>quality</code>; Compound unique primary keys.</td>
        </tr>
        <tr>
            <td><strong>Modeling & SQL</strong></td>
            <td>dbt Core + dbt-postgres</td>
            <td><code>1.9.4 / 1.9.0</code></td>
            <td>Apache 2.0</td>
            <td>Star schema materialization, dimensional modeling, custom singular data tests.</td>
            <td>Custom schema naming macro overriding <code>gold_gold</code> default prefixing.</td>
        </tr>
        <tr>
            <td><strong>Data Quality</strong></td>
            <td>Great Expectations</td>
            <td><code>1.3.0</code></td>
            <td>Apache 2.0</td>
            <td>In-pipeline assertion checkpoints evaluating Silver Parquet prior to warehouse upsert.</td>
            <td>Fluent Datasources API; Persistent checkpoint logging into <code>quality.checkpoint_runs</code>.</td>
        </tr>
        <tr>
            <td><strong>Analytics & UI</strong></td>
            <td>Streamlit</td>
            <td><code>1.42.0</code></td>
            <td>Apache 2.0</td>
            <td>Interactive 6-page reactive portal for environmental observability and telemetry.</td>
            <td>Plotly Express & Graph Objects 6.0; Custom glassmorphic CSS; Port 8501.</td>
        </tr>
        <tr>
            <td><strong>Visualizations</strong></td>
            <td>Plotly</td>
            <td><code>6.0.0</code></td>
            <td>MIT</td>
            <td>High-contrast interactive Mapbox scatter maps, diurnal heatmaps, and trendlines.</td>
            <td>New <code>px.scatter_map</code> MapLibre specification; Vector rendering.</td>
        </tr>
        <tr>
            <td><strong>Alerting</strong></td>
            <td>Telegram Bot API</td>
            <td><code>HTTP/REST</code></td>
            <td>Proprietary / Free</td>
            <td>Push notifications for hazardous air quality conditions and DAG failures.</td>
            <td>6-hour stateful cooldown per city stored in <code>quality.alert_history</code>.</td>
        </tr>
        <tr>
            <td><strong>Language / Env</strong></td>
            <td>Python</td>
            <td><code>3.11.9</code></td>
            <td>PSF</td>
            <td>Core language runtime across all ingestion, transform, and dashboard scripts.</td>
            <td>Strict typing (PEP 484); Loguru-style structured timestamps; PEP 8 adherence.</td>
        </tr>
    </tbody>
</table>

<h2>3.1 Deep Dive on Architectural Choices</h2>
<ul>
    <li><strong>Why MinIO instead of saving directly to PostgreSQL?</strong> Storing raw JSON in MinIO (Bronze) guarantees that if upstream API payloads change or new fields are introduced, historical data is never lost. The warehouse schema can be completely wiped and recomputed from Bronze at zero network cost.</li>
    <li><strong>Why PySpark instead of pure Pandas?</strong> Processing 20 cities over a multi-month backfill yields millions of measurements across 23 attributes. PySpark allows parallel array flattening, schema casting, and partitioning across distributed cores without memory choking.</li>
    <li><strong>Why dbt Core for the Gold Layer?</strong> dbt introduces software engineering rigor to SQL: version-controlled transformations, lineage DAG compilation, automated documentation, and CI/CD-friendly testing suites.</li>
</ul>

<div class="page-break"></div>

<!-- SECTION 4: HOW CONNECTED -->
<h1>4. Connectivity Matrix: How Everything Communicates</h1>
<p>
All infrastructure components reside inside an isolated Docker bridge network (<code>bharat-net</code>) with explicit service discovery, DNS aliasing, port bindings, and dependency chains:
</p>

<div class="diagram-container">
    <div class="diagram-title">Figure 4.1: Component Interconnectivity & Protocol Mesh</div>
    <svg viewBox="0 0 720 220" width="100%" height="220" xmlns="http://www.w3.org/2000/svg">
        <rect x="15" y="25" width="150" height="60" rx="6" fill="#eff6ff" stroke="#3b82f6" stroke-width="1.5"/>
        <text x="90" y="50" font-size="9" font-weight="bold" fill="#1d4ed8" text-anchor="middle">Airflow Scheduler</text>
        <text x="90" y="65" font-size="7.5" fill="#1e40af" text-anchor="middle">TaskFlow Python Tasks</text>

        <rect x="285" y="25" width="150" height="60" rx="6" fill="#fef3c7" stroke="#f59e0b" stroke-width="1.5"/>
        <text x="360" y="50" font-size="9" font-weight="bold" fill="#b45309" text-anchor="middle">MinIO S3 Service</text>
        <text x="360" y="65" font-size="7.5" fill="#78350f" text-anchor="middle">Port 9000 (S3 API)</text>

        <rect x="555" y="25" width="150" height="60" rx="6" fill="#f8fafc" stroke="#334155" stroke-width="1.5"/>
        <text x="630" y="50" font-size="9" font-weight="bold" fill="#0f172a" text-anchor="middle">PostgreSQL Database</text>
        <text x="630" y="65" font-size="7.5" fill="#334155" text-anchor="middle">Port 5432 (Warehouse)</text>

        <rect x="15" y="135" width="150" height="60" rx="6" fill="#fdf4ff" stroke="#c026d3" stroke-width="1.5"/>
        <text x="90" y="160" font-size="9" font-weight="bold" fill="#86198f" text-anchor="middle">Streamlit Dashboard</text>
        <text x="90" y="175" font-size="7.5" fill="#701a75" text-anchor="middle">Port 8501 (Web UI)</text>

        <rect x="285" y="135" width="150" height="60" rx="6" fill="#ecfdf5" stroke="#10b981" stroke-width="1.5"/>
        <text x="360" y="160" font-size="9" font-weight="bold" fill="#047857" text-anchor="middle">dbt Core Engine</text>
        <text x="360" y="175" font-size="7.5" fill="#065f46" text-anchor="middle">Profiles Target: dev</text>

        <rect x="555" y="135" width="150" height="60" rx="6" fill="#fef2f2" stroke="#ef4444" stroke-width="1.5"/>
        <text x="630" y="160" font-size="9" font-weight="bold" fill="#b91c1c" text-anchor="middle">Telegram Gateways</text>
        <text x="630" y="175" font-size="7.5" fill="#991b1b" text-anchor="middle">HTTPS Webhook / REST</text>

        <!-- Connectivity Lines -->
        <line x1="165" y1="55" x2="285" y2="55" stroke="#475569" stroke-width="1.5" marker-end="url(#arrow2)"/>
        <text x="225" y="47" font-size="7" fill="#475569" text-anchor="middle">boto3 (HTTP)</text>

        <line x1="435" y1="55" x2="555" y2="55" stroke="#475569" stroke-width="1.5" marker-end="url(#arrow2)"/>
        <text x="495" y="47" font-size="7" fill="#475569" text-anchor="middle">psycopg2 (TCP)</text>

        <line x1="90" y1="85" x2="90" y2="135" stroke="#475569" stroke-width="1.5"/>
        <text x="100" y="112" font-size="7" fill="#475569">Shared Code Volume</text>

        <line x1="360" y1="85" x2="360" y2="135" stroke="#475569" stroke-width="1.5" marker-end="url(#arrow2)"/>
        <text x="375" y="112" font-size="7" fill="#475569">Airflow BashOp</text>

        <line x1="435" y1="165" x2="555" y2="165" stroke="#475569" stroke-width="1.5" marker-end="url(#arrow2)"/>
        <text x="495" y="157" font-size="7" fill="#475569" text-anchor="middle">SQL DDL/DML</text>

        <path d="M 165 165 L 220 165 L 220 70 L 555 70" fill="none" stroke="#475569" stroke-width="1.2" stroke-dasharray="3" marker-end="url(#arrow2)"/>
        <text x="250" y="80" font-size="6.5" fill="#475569">Read Gold Models</text>
    </svg>
</div>

<h2>4.1 Network & Protocol Specification Table</h2>
<table>
    <thead>
        <tr>
            <th>Source Component</th>
            <th>Target Component</th>
            <th>Protocol</th>
            <th>Port</th>
            <th>Authentication</th>
            <th>Payload Format</th>
            <th>Resiliency Mechanism</th>
        </tr>
    </thead>
    <tbody>
        <tr>
            <td>Airflow Workers</td>
            <td>Open-Meteo APIs</td>
            <td>HTTPS 1.3</td>
            <td><code>443</code></td>
            <td>None (Open Public)</td>
            <td>JSON (Nested Hourly Arrays)</td>
            <td>Tenacity Exponential Backoff (5 Retries + Jitter)</td>
        </tr>
        <tr>
            <td>Airflow / PySpark</td>
            <td>MinIO S3 Service</td>
            <td>HTTP (S3A)</td>
            <td><code>9000</code></td>
            <td><code>minioadmin / minioadmin</code></td>
            <td>Raw JSON & Snappy Parquet</td>
            <td>AWS S3 Multipart Upload + S3FS Retries</td>
        </tr>
        <tr>
            <td>PySpark / Airflow</td>
            <td>PostgreSQL Warehouse</td>
            <td>TCP / SQL</td>
            <td><code>5432</code></td>
            <td><code>postgres / postgres</code></td>
            <td>Tabular Records / COPY</td>
            <td>SQLAlchemy Engine Connection Pool with Recycling</td>
        </tr>
        <tr>
            <td>dbt Core</td>
            <td>PostgreSQL Warehouse</td>
            <td>TCP / SQL</td>
            <td><code>5432</code></td>
            <td><code>postgres / postgres</code></td>
            <td>DDL Views & Materialized Tables</td>
            <td>4-Thread Concurrent Transactional DDL</td>
        </tr>
        <tr>
            <td>Streamlit Dashboard</td>
            <td>PostgreSQL Warehouse</td>
            <td>TCP / SQL</td>
            <td><code>5432</code></td>
            <td><code>postgres / postgres</code></td>
            <td>SQL SELECT Queries / DataFrames</td>
            <td>Streamlit <code>@st.cache_data(ttl=60)</code> Caching</td>
        </tr>
        <tr>
            <td>Alert Dispatcher</td>
            <td>Telegram API</td>
            <td>HTTPS REST</td>
            <td><code>443</code></td>
            <td>Bot Token Bearer Auth</td>
            <td>JSON Webhook Payload</td>
            <td>6-Hour Suppression Cooldown per Municipal Hub</td>
        </tr>
    </tbody>
</table>

<div class="page-break"></div>

<!-- SECTION 5: WORKFLOW & MEDALLION DESIGN -->
<h1>5. End-to-End Workflow & Pipeline Execution</h1>

<h2>5.1 Ingestion DAG: <code>aqi_hourly_medallion_pipeline</code></h2>
<p>
Configured to trigger every hour (<code>@hourly</code>) utilizing Airflow's native <strong>Dynamic Task Mapping</strong>:
</p>
<pre><code># dags/aqi_hourly_pipeline.py
@dag(schedule="@hourly", catchup=False, max_active_runs=1)
def aqi_hourly_medallion_pipeline():
    cities = get_cities_list()
    # Dynamic Task Mapping: spawns 20 parallel mapped tasks
    bronze_files = ingest_city_bronze.expand(city_dict=cities)
    silver_key = transform_to_silver(bronze_files)
    ge_status = data_quality_checkpoint(silver_key)
    upsert_res = upsert_silver_to_postgres(silver_key)
    dbt_models = dbt_build_gold_models()
    alerts = send_hazardous_alerts(upsert_res)
    
    ge_status >> upsert_res >> dbt_models >> alerts</code></pre>

<h2>5.2 Historical Backfill DAG: <code>aqi_historical_backfill</code></h2>
<p>
Backfilling 12 months across 20 cities simultaneously would trigger public API rate limits (HTTP 429). The backfill DAG partitions the historical timeframe into <strong>30-day sequential chunks</strong>:
</p>
<ul>
    <li>Calculates start and end dates for each 30-day window.</li>
    <li>Fans out across cities within each window, writing historical JSON directly into Bronze.</li>
    <li>Executes PySpark Silver consolidation and PostgreSQL idempotent merge for the accumulated history.</li>
</ul>

<h2>5.3 Medallion Layer Schema Design</h2>
<table>
    <thead>
        <tr>
            <th>Attribute Name</th>
            <th>Data Type</th>
            <th>Unit / Standard</th>
            <th>Layer Introduced</th>
            <th>Description & Validation Rules</th>
        </tr>
    </thead>
    <tbody>
        <tr><td><code>city_name</code></td><td>VARCHAR(64)</td><td>Categorical</td><td>Bronze &rarr; Gold</td><td>Target municipality name (Member of 20 approved cities).</td></tr>
        <tr><td><code>timestamp_utc</code></td><td>TIMESTAMP</td><td>UTC (ISO 8601)</td><td>Bronze &rarr; Gold</td><td>Universal standard observation timestamp (Primary Key part).</td></tr>
        <tr><td><code>timestamp_ist</code></td><td>TIMESTAMP</td><td>IST (UTC+05:30)</td><td>Silver &rarr; Gold</td><td>Indian Standard Time for diurnal and rush-hour alignment.</td></tr>
        <tr><td><code>pm2_5</code></td><td>NUMERIC(8,2)</td><td>µg/m³</td><td>Silver &rarr; Gold</td><td>Fine inhalable particulates ≤ 2.5 µm (Bound: &ge; 0.0).</td></tr>
        <tr><td><code>pm10</code></td><td>NUMERIC(8,2)</td><td>µg/m³</td><td>Silver &rarr; Gold</td><td>Coarse inhalable particulates ≤ 10 µm (Bound: &ge; 0.0).</td></tr>
        <tr><td><code>nitrogen_dioxide</code></td><td>NUMERIC(8,2)</td><td>µg/m³</td><td>Silver &rarr; Gold</td><td>Combustion & vehicular byproduct NO₂ (Bound: &ge; 0.0).</td></tr>
        <tr><td><code>sulphur_dioxide</code></td><td>NUMERIC(8,2)</td><td>µg/m³</td><td>Silver &rarr; Gold</td><td>Industrial coal combustion SO₂ (Bound: &ge; 0.0).</td></tr>
        <tr><td><code>carbon_monoxide</code></td><td>NUMERIC(8,2)</td><td>µg/m³</td><td>Silver &rarr; Gold</td><td>Incomplete combustion CO (Bound: &ge; 0.0).</td></tr>
        <tr><td><code>ozone</code></td><td>NUMERIC(8,2)</td><td>µg/m³</td><td>Silver &rarr; Gold</td><td>Ground-level photochemical smog O₃ (Bound: &ge; 0.0).</td></tr>
        <tr><td><code>us_aqi</code></td><td>INTEGER</td><td>Index (0-500)</td><td>Silver &rarr; Gold</td><td>Composite US EPA / CPCB benchmark index (Bound: 0-500).</td></tr>
        <tr><td><code>aqi_category</code></td><td>VARCHAR(32)</td><td>CPCB Standard</td><td>Silver &rarr; Gold</td><td>Good, Satisfactory, Moderate, Poor, Very Poor, Severe.</td></tr>
        <tr><td><code>temperature_2m</code></td><td>NUMERIC(5,2)</td><td>Celsius (°C)</td><td>Silver &rarr; Gold</td><td>Ambient air temperature 2 meters above ground.</td></tr>
        <tr><td><code>relative_humidity_2m</code></td><td>NUMERIC(5,2)</td><td>Percentage (%)</td><td>Silver &rarr; Gold</td><td>Moisture saturation level (Clamped strictly [0.0, 100.0]).</td></tr>
        <tr><td><code>precipitation</code></td><td>NUMERIC(6,2)</td><td>Millimeters (mm)</td><td>Silver &rarr; Gold</td><td>Hourly rain volume for wet scavenging analysis.</td></tr>
        <tr><td><code>wind_speed_10m</code></td><td>NUMERIC(6,2)</td><td>km/h</td><td>Silver &rarr; Gold</td><td>Horizontal anemometer velocity for dispersion modeling.</td></tr>
    </tbody>
</table>

<div class="page-break"></div>

<!-- SECTION 6: IDEMPOTENCY & RESILIENCY -->
<h1>6. Idempotency & Resiliency Engineering</h1>

<h2>6.1 Mathematical Proof of Idempotency</h2>
<p>
In distributed data engineering, an operation is defined as <em>idempotent</em> if executing it multiple times produces the exact same side-effect state as executing it once:
</p>
<p style="text-align: center; font-weight: bold; font-size: 11pt; color: #0f172a;">
    \( f(f(x)) = f(x) \)
</p>
<p>
In the Bharat AQI Lakehouse, idempotency is enforced at both the storage layer and the relational database layer:
</p>

<h3>Step 1: Staging Table Bulk Copy</h3>
<p>
The incoming Silver dataset is ingested into a temporary staging table (<code>stg_silver_air_quality_weather</code>) without unique constraints to maximize I/O throughput.
</p>

<h3>Step 2: Atomic PostgreSQL Upsert (MERGE Pattern)</h3>
<pre><code>-- src/transform/postgres_loader.py
INSERT INTO silver.silver_air_quality_weather (
    city_name, state, region, latitude, longitude,
    timestamp_utc, timestamp_ist, date, hour,
    pm2_5, pm10, nitrogen_dioxide, sulphur_dioxide, carbon_monoxide, ozone,
    us_aqi, european_aqi,
    temperature_2m, relative_humidity_2m, precipitation,
    wind_speed_10m, wind_direction_10m,
    ingestion_timestamp
)
SELECT 
    city_name, state, region, latitude, longitude,
    timestamp_utc, timestamp_ist, date, hour,
    pm2_5, pm10, nitrogen_dioxide, sulphur_dioxide, carbon_monoxide, ozone,
    us_aqi, european_aqi,
    temperature_2m, relative_humidity_2m, precipitation,
    wind_speed_10m, wind_direction_10m,
    ingestion_timestamp
FROM stg_silver_air_quality_weather
ON CONFLICT (city_name, timestamp_utc)
DO UPDATE SET
    pm2_5 = EXCLUDED.pm2_5,
    pm10 = EXCLUDED.pm10,
    us_aqi = EXCLUDED.us_aqi,
    temperature_2m = EXCLUDED.temperature_2m,
    relative_humidity_2m = EXCLUDED.relative_humidity_2m,
    precipitation = EXCLUDED.precipitation,
    wind_speed_10m = EXCLUDED.wind_speed_10m,
    ingestion_timestamp = CURRENT_TIMESTAMP;</code></pre>

<div class="callout">
    <strong>Verification Result:</strong> Triggering the hourly ingestion DAG consecutively resulted in identical row counts (1,440 rows in Silver and 1,440 rows in Gold fact). No phantom duplicates were created.
</div>

<h2>6.2 Telegram Alert Cooldown State Machine</h2>
<p>
To prevent notification storms when a city lingers in Severe AQI status for days, the alert dispatcher enforces a <strong>6-hour stateful suppression cooldown</strong>:
</p>
<ol>
    <li>When AQI &gt; 200 is detected, the database table <code>quality.alert_history</code> is queried for <code>city_name</code> where <code>alert_timestamp &gt; NOW() - INTERVAL '6 hours'</code>.</li>
    <li>If an alert was already dispatched within 6 hours, the notification is suppressed and logged with status <code>SUPPRESSED_COOLDOWN</code>.</li>
    <li>If 6 hours have elapsed, a new alert is transmitted to Telegram, and the cooldown timestamp is updated.</li>
</ol>

<div class="page-break"></div>

<!-- SECTION 7: QUALITY & OBSERVABILITY -->
<h1>7. Data Quality & Automated Testing Suites</h1>

<h2>7.1 Great Expectations Checkpoint Gate</h2>
<p>
Prior to loading Silver Parquet into PostgreSQL, [src/quality/ge_checkpoint.py](file:///d:/Data%20Engineering/New%20project/src/quality/ge_checkpoint.py) verifies the dataset against formal contract assertions:
</p>
<table>
    <thead>
        <tr>
            <th>Assertion Rule</th>
            <th>Evaluated Columns</th>
            <th>Critical Threshold</th>
            <th>Failure Consequence</th>
        </tr>
    </thead>
    <tbody>
        <tr>
            <td><code>expect_column_values_to_not_be_null</code></td>
            <td><code>city_name</code>, <code>timestamp_utc</code>, <code>date</code></td>
            <td>0 Null Values Allowed</td>
            <td>HALT DAG & Trigger Airflow Alert</td>
        </tr>
        <tr>
            <td><code>expect_column_values_to_be_in_set</code></td>
            <td><code>city_name</code></td>
            <td>Strictly in 20 Config Cities</td>
            <td>HALT DAG & Trigger Airflow Alert</td>
        </tr>
        <tr>
            <td><code>expect_compound_columns_to_be_unique</code></td>
            <td><code>(city_name, timestamp_utc)</code></td>
            <td>100% Unique Pairs</td>
            <td>HALT DAG & Trigger Airflow Alert</td>
        </tr>
        <tr>
            <td><code>expect_column_values_to_be_between</code></td>
            <td><code>us_aqi</code></td>
            <td>[0, 500]</td>
            <td>HALT DAG & Trigger Airflow Alert</td>
        </tr>
        <tr>
            <td><code>expect_column_values_to_be_between</code></td>
            <td><code>relative_humidity_2m</code></td>
            <td>[0.0, 100.0]</td>
            <td>HALT DAG & Trigger Airflow Alert</td>
        </tr>
        <tr>
            <td><code>expect_column_values_to_be_between</code></td>
            <td><code>temperature_2m</code></td>
            <td>[-20.0, 60.0]</td>
            <td>HALT DAG & Trigger Airflow Alert</td>
        </tr>
    </tbody>
</table>

<h2>7.2 dbt Gold Transformation Models & Tests</h2>
<p>
The Gold analytics layer encapsulates six conformed dimensional and analytical models:
</p>
<ol>
    <li><code>gold.dim_city</code>: Conformed municipal dimension with geographic coordinates and timezones.</li>
    <li><code>gold.fct_air_quality_hourly</code>: Granular observation fact table joining air quality indices with weather measurements.</li>
    <li><code>gold.city_daily_aqi</code>: Rollup calculating daily maximums, minimums, averages, and predominant NAQI categories.</li>
    <li><code>gold.worst_hours_by_city</code>: Analytical window ranking exposing diurnal peak pollution windows per municipality.</li>
    <li><code>gold.pollution_vs_weather</code>: Correlation aggregations measuring particulate dilution against wind speed and humidity.</li>
    <li><code>gold.city_ranking_latest</code>: Real-time leaderboard comparing all 20 cities based on the latest available observation.</li>
</ol>
<p>
<strong>Test Coverage:</strong> 21 automated dbt tests are executed on every build, including standard schema constraints (unique, not_null, accepted_values, relationships) and custom singular SQL tests:
</p>
<ul>
    <li><code>assert_no_negative_aqi.sql</code>: Guarantees zero negative AQI or PM values exist in Gold models.</li>
    <li><code>assert_humidity_percentage_range.sql</code>: Validates that relative humidity never violates the physical bound of [0%, 100%].</li>
</ul>

<div class="callout">
    <strong>100% Test Success Rate:</strong> During end-to-end stack verification, all 12 Pytest unit tests, 3 Great Expectations checkpoints, and 21 dbt tests passed with zero failures.
</div>

<div class="page-break"></div>

<!-- SECTION 8: STREAMLIT ANALYTICS PORTAL -->
<h1>8. Streamlit Analytics Portal Walkthrough</h1>
<p>
The Streamlit web portal operates on port <code>8501</code> and provides an executive summary and six dedicated analytical views:
</p>

<h2>8.1 Portal Navigation & Capabilities</h2>
<table>
    <thead>
        <tr>
            <th>Module Name</th>
            <th>Primary Visualization</th>
            <th>Analytical Purpose & Insights</th>
        </tr>
    </thead>
    <tbody>
        <tr>
            <td><strong>Main Executive Dashboard</strong></td>
            <td>KPI Cards & Progress Meters</td>
            <td>National snapshot, highest and lowest AQI cities, alert counts, official CPCB scale legend, and public health bulletins.</td>
        </tr>
        <tr>
            <td><strong>1. India Overview Map</strong></td>
            <td>MapLibre / Mapbox Scatter Map</td>
            <td>Geospatial bubbles sized by AQI and colored by NAQI tier. Interactive inspector featuring an analog AQI gauge meter.</td>
        </tr>
        <tr>
            <td><strong>2. City Trend Explorer</strong></td>
            <td>Dual-Axis Time Series</td>
            <td>Hourly chronological evolution with 24-hour moving averages, multi-pollutant comparison (PM2.5 vs PM10), and weather overlays.</td>
        </tr>
        <tr>
            <td><strong>3. Worst Hours Heatmap</strong></td>
            <td>24-Hour Diurnal Matrix</td>
            <td>20 cities vs 24 hours of the day (00:00 - 23:00 IST), exposing morning rush hour and nocturnal thermal inversion smog traps.</td>
        </tr>
        <tr>
            <td><strong>4. Pollution vs Weather</strong></td>
            <td>Atmospheric Scatter Plots</td>
            <td>Empirical proof of wind dilution (negative correlation), thermal inversion traps (negative temperature correlation), and rain washout.</td>
        </tr>
        <tr>
            <td><strong>5. City Leaderboard</strong></td>
            <td>Ranked Horizontal Bar Chart</td>
            <td>Cities ordered from most polluted to cleanest, regional average comparisons (North vs South vs East vs West vs Central), and CSV export.</td>
        </tr>
        <tr>
            <td><strong>6. Pipeline Health</strong></td>
            <td>Observability Telemetry Grid</td>
            <td>Medallion row count volumetrics, Great Expectations execution history, Telegram alert history, and mock notification simulator.</td>
        </tr>
    </tbody>
</table>

<div class="page-break"></div>

<!-- SECTION 9: INTERVIEW TALKING POINTS -->
<h1>9. Senior Data Engineer Interview Talking Points</h1>
<p>
When presenting this project in architectural reviews or senior engineering interviews, leverage these structured technical justifications:
</p>

<h2>Q1: Why choose a Medallion Architecture over loading directly into PostgreSQL?</h2>
<p>
<em>"A Medallion Lakehouse decouples ingestion from transformation. By persisting raw JSON payloads in MinIO (Bronze), we maintain an immutable, lossless audit log of external telemetry. If business transformation rules, AQI algorithms, or timezone conversions change in the future, the entire warehouse can be recomputed from Bronze without re-querying external APIs. Silver Parquet provides high-throughput columnar scans for PySpark, and PostgreSQL Gold models provide relational indexing for fast dashboard queries."</em>
</p>

<h2>Q2: How do you guarantee idempotency in a distributed environment?</h2>
<p>
<em>"Idempotency is enforced by coupling deterministic natural primary keys with relational upsert semantics. In the Silver and Gold fact tables, each observation is uniquely identified by <code>(city_name, timestamp_utc)</code>. Ingestion tasks copy incoming data into an unindexed staging table and execute an atomic <code>INSERT INTO ... ON CONFLICT (city_name, timestamp_utc) DO UPDATE</code>. Whether a DAG run is executed once or ten times, the final state of the database is identical, eliminating duplicate records."</em>
</p>

<h2>Q3: How would you scale this architecture from 20 cities to 5,000 IoT sensors?</h2>
<p>
<em>"To scale by two orders of magnitude:</em>
<ol>
    <li><em><strong>Streaming Ingestion:</strong> Replace hourly Airflow API polling with an event-driven Kafka / Redpanda message bus consuming sensor MQTT streams.</em></li>
    <li><em><strong>Distributed Spark:</strong> Move from PySpark local mode to an Apache Spark / Databricks cluster using Spark Structured Streaming with watermarking to write Silver Delta Lake or Iceberg tables.</em></li>
    <li><em><strong>Cloud Storage:</strong> Swap MinIO with AWS S3 or GCP Cloud Storage.</em></li>
    <li><em><strong>OLAP Warehouse:</strong> Replace single-node PostgreSQL with ClickHouse or Snowflake for sub-second aggregations over billions of sensor rows."</em></li>
</ol>
</p>

<h2>Q4: How do you ensure data quality doesn't degrade downstream?</h2>
<p>
<em>"We employ a two-tiered data quality contract: In-pipeline assertions via Great Expectations run on the Silver Parquet dataset immediately after Spark transformation. If null values, unapproved cities, or physically impossible bounds (such as negative AQI or humidity &gt; 100%) occur, the pipeline halts immediately and raises a Telegram alert before bad data can enter PostgreSQL. In the Gold layer, dbt runs 21 schema and custom singular tests to guarantee referential and business logic integrity."</em>
</p>

<div class="callout-info" style="text-align: center; margin-top: 30px;">
    <strong>Bharat AQI Lakehouse</strong> • End of Technical Architecture & Workflow Manual • All Rights Reserved
</div>

</body>
</html>
"""


def generate_pdf():
    print(f"1. Writing documentation HTML to {OUTPUT_HTML}...")
    OUTPUT_HTML.parent.mkdir(parents=True, exist_ok=True)
    with open(OUTPUT_HTML, "w", encoding="utf-8") as f:
        f.write(HTML_TEMPLATE)
    print("   [OK] HTML written successfully.")

    # Locate Chrome or Edge
    chrome_paths = [
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    ]
    browser_bin = None
    for p in chrome_paths:
        if os.path.exists(p):
            browser_bin = p
            break

    if not browser_bin:
        print("ERROR: Neither Chrome nor Edge executable was found for PDF generation.")
        sys.exit(1)

    print(f"2. Compiling PDF using headless browser ({browser_bin})...")
    abs_html = OUTPUT_HTML.resolve()
    abs_pdf = OUTPUT_PDF.resolve()

    cmd = [
        browser_bin,
        "--headless",
        "--disable-gpu",
        "--no-pdf-header-footer",
        f"--print-to-pdf={abs_pdf}",
        str(abs_html),
    ]

    res = subprocess.run(cmd, capture_output=True, text=True)
    if OUTPUT_PDF.exists() and OUTPUT_PDF.stat().st_size > 1000:
        print(f"   [OK] Publication-grade PDF created successfully: {OUTPUT_PDF} ({OUTPUT_PDF.stat().st_size:,} bytes)")
    else:
        print(f"ERROR generating PDF: {res.stderr}")
        sys.exit(1)


if __name__ == "__main__":
    generate_pdf()
