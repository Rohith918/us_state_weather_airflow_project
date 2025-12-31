# US State Weather Airflow Project

Pipeline that pulls 5 years of hourly weather history per US state and builds
bronze, silver, and gold datasets in CSV format. Orchestrated with Apache Airflow
and backed by Postgres.

## What it does

- **Bronze**: fetches hourly weather history from Open-Meteo Archive and writes
  `hourly_weather.csv` per state/date-range folder.
- **Silver**: validates schema, coerces types, fills numeric nulls with means, and
  writes a consolidated `hourly_weather.csv`.
- **Gold**: produces daily, current-week daily, monthly, and yearly aggregates
  with temperature, wind, and humidity stats.

![Pipeline diagram](docs/pipeline.svg)

![Architecture diagram](docs/architecture.svg)

## Project layout

- `dags/us_state_weather_pipeline.py` Airflow DAG
- `scripts/bronze.py` data extraction and bronze write
- `scripts/silver.py` validation and silver write
- `scripts/gold.py` gold aggregations
- `data/` output storage (mounted into the Airflow container)

## Outputs

All outputs are CSV and written atomically (temp file then replace).

Bronze:
- `data/bronze/state=STATE/date=YYYY-MM-DD_to_YYYY-MM-DD/hourly_weather.csv`

Silver:
- `data/silver/hourly_weather.csv`

Gold:
- `data/gold/daily_state_weather.csv`
- `data/gold/weekly_state_weather.csv` (current week only)
- `data/gold/monthly_state_weather.csv`
- `data/gold/yearly_state_weather.csv`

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
