
import os
import random
from pathlib import Path
import requests
from datetime import datetime, timedelta
import time
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
import pandas as pd

BASE_URL = "https://archive-api.open-meteo.com/v1/archive"

def fetch_weather(state, lat, lon):
    end_date = datetime.utcnow().date()
    start_date = end_date - timedelta(days=5 * 365)
    session = requests.Session()
    max_attempts = int(os.getenv("OPEN_METEO_MAX_ATTEMPTS", "8"))
    retries = Retry(
        total=5,
        backoff_factor=2,
        status_forcelist=[429, 500, 502, 503, 504],
        allowed_methods=["GET"],
        raise_on_status=False,
        respect_retry_after_header=True,
    )
    session.mount("https://", HTTPAdapter(max_retries=retries))

    combined = {"hourly": {"time": [], "temperature_2m": [], "relative_humidity_2m": [], "wind_speed_10m": []}}
    cursor = start_date
    while cursor <= end_date:
        chunk_end = min(cursor + timedelta(days=180), end_date)
        params = {
            "latitude": lat,
            "longitude": lon,
            "hourly": "temperature_2m,relative_humidity_2m,wind_speed_10m",
            "start_date": cursor.isoformat(),
            "end_date": chunk_end.isoformat(),
            "timezone": "UTC",
        }
        data = None
        for attempt in range(max_attempts):
            try:
                response = session.get(BASE_URL, params=params, timeout=(10, 120))
                if response.status_code == 429:
                    retry_after = response.headers.get("Retry-After")
                    wait = min(120, 2 ** attempt)
                    if retry_after and retry_after.isdigit():
                        wait = int(retry_after)
                    time.sleep(wait + random.uniform(0, 1.5))
                    continue
                response.raise_for_status()
                data = response.json()
                break
            except requests.exceptions.RequestException:
                if attempt == max_attempts - 1:
                    raise
                time.sleep(min(60, 2 ** attempt) + random.uniform(0, 1.5))
        if data is None:
            raise requests.exceptions.RequestException(
                f"Failed to fetch data for {state} {cursor} to {chunk_end}"
            )

        hourly = data.get("hourly", {})
        combined["hourly"]["time"].extend(hourly.get("time", []))
        combined["hourly"]["temperature_2m"].extend(hourly.get("temperature_2m", []))
        combined["hourly"]["relative_humidity_2m"].extend(hourly.get("relative_humidity_2m", []))
        combined["hourly"]["wind_speed_10m"].extend(hourly.get("wind_speed_10m", []))

        time.sleep(0.5)
        cursor = chunk_end + timedelta(days=1)

    return combined

def save_bronze(state, payload):
    end_date = datetime.utcnow().date()
    start_date = end_date - timedelta(days=5 * 365)
    date_range = f"{start_date.isoformat()}_to_{end_date.isoformat()}"
    hourly = payload["hourly"]
    df = pd.DataFrame(
        {
            "state": state,
            "timestamp": hourly["time"],
            "temperature_2m": hourly["temperature_2m"],
            "humidity": hourly["relative_humidity_2m"],
            "wind_speed": hourly["wind_speed_10m"],
        }
    )
    output_dir = Path("data") / "bronze" / f"state={state}" / f"date={date_range}"
    output_dir.mkdir(parents=True, exist_ok=True)
    df.to_csv(output_dir / "hourly_weather.csv", index=False)
