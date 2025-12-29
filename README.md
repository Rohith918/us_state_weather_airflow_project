# US State Weather Airflow Project

Pipeline that pulls 5 years of hourly weather history per US state and builds
bronze, silver, and gold datasets in MongoDB. Orchestrated with Apache Airflow
and backed by Postgres for Airflow metadata.

## What it does

- **Bronze**: fetches hourly weather history from Open-Meteo Archive and writes
  documents into a per-state/date-range MongoDB collection.
- **Silver**: validates schema, coerces types, fills numeric nulls with means, and
  writes a consolidated `silver_hourly_weather` collection.
- **Gold**: produces daily, current-week daily, monthly, and yearly aggregates
  with temperature, wind, and humidity stats in MongoDB.

![Pipeline diagram](docs/pipeline.svg)

![Architecture diagram](docs/architecture.svg)

## Project layout

- `dags/us_state_weather_pipeline.py` Airflow DAG
- `scripts/bronze.py` data extraction and bronze write
- `scripts/silver.py` validation and silver write
- `scripts/gold.py` gold aggregations
- `data/` local output storage (unused by the MongoDB-backed pipeline)

## Outputs

All outputs are stored in MongoDB collections.

Bronze:
- `bronze_state_{state}_date_{date_range}_hourly_weather`

Silver:
- `silver_hourly_weather`

Gold:
- `gold_daily_state_weather`
- `gold_weekly_state_weather` (current week only)
- `gold_monthly_state_weather`
- `gold_yearly_state_weather`

## Run with Docker

Start the stack:

```bash
docker compose down
docker compose up airflow-init
docker compose up -d
```

Airflow UI: `http://localhost:8080`

Login:
- user: `admin`
- password: `admin`

Trigger the DAG from the Airflow UI or via CLI if you prefer.

## Notes

- Data range is **today back 5 years** (fixed by days, not leap-year aware).
- The DAG uses the LocalExecutor with Postgres metadata DB.
- If you change the DAG or scripts, restart containers to pick up changes.

## Troubleshooting

If DAGs are missing or broken:
- Check container logs: `docker compose logs airflow --tail=200`
- Ensure the `scripts/` directory exists and is mounted.

If the DB fails to initialize:
- Re-run the init service: `docker compose up airflow-init`
- If needed, reset: `docker compose down -v` (removes the DB volume)
