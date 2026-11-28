#!/bin/bash
set -e

echo "Running Bharat AQI Lakehouse Postgres init script..."

# Create airflow database if not exists
psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" <<-EOSQL
    SELECT 'CREATE DATABASE airflow'
    WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = 'airflow')\gexec
    SELECT 'CREATE DATABASE warehouse'
    WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = 'warehouse')\gexec
    GRANT ALL PRIVILEGES ON DATABASE airflow TO $POSTGRES_USER;
    GRANT ALL PRIVILEGES ON DATABASE warehouse TO $POSTGRES_USER;
EOSQL

echo "Configuring schemas in warehouse..."
psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "warehouse" <<-EOSQL
    CREATE SCHEMA IF NOT EXISTS bronze;
    CREATE SCHEMA IF NOT EXISTS silver;
    CREATE SCHEMA IF NOT EXISTS gold;
    CREATE SCHEMA IF NOT EXISTS quality;
    GRANT ALL ON SCHEMA bronze TO $POSTGRES_USER;
    GRANT ALL ON SCHEMA silver TO $POSTGRES_USER;
    GRANT ALL ON SCHEMA gold TO $POSTGRES_USER;
    GRANT ALL ON SCHEMA quality TO $POSTGRES_USER;
EOSQL

echo "Postgres initialization complete."
