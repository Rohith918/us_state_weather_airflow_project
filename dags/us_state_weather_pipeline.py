
from airflow import DAG
from airflow.decorators import task
from airflow.utils.dates import days_ago
import pendulum
from scripts.states import STATES
from scripts.bronze import fetch_weather, save_bronze
from scripts.silver import flatten_hourly
from scripts.gold import daily_summary
from datetime import timedelta

default_args = {
    'owner':'data-engineer',
    'retries':3,
    'retry_delay':timedelta(minutes=5),
    'execution_timeout': timedelta(minutes=30),
}

with DAG(
    dag_id='us_state_weather_pipeline',
    start_date=pendulum.now("America/Chicago").subtract(days=1),
    schedule_interval='0 12 * * *',
    default_args=default_args,
    catchup=False,
    tags=['weather','open-meteo']
) as dag:

    @task
    def load_states():
        return [{'state':s,'lat':lat,'lon':lon} for s,(lat,lon) in STATES.items()]

    @task(max_active_tis_per_dag=5)
    def ingest_state(state_obj):
        payload = fetch_weather(state_obj['state'],state_obj['lat'],state_obj['lon'])
        save_bronze(state_obj['state'], payload)

    @task
    def silver():
        flatten_hourly()

    @task
    def gold():
        daily_summary()

    states = load_states()
    ingest_state.expand(state_obj=states) >> silver() >> gold()
