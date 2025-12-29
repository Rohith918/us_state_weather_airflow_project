
import requests
from datetime import datetime, timedelta
import time
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from scripts.mongo_utils import bronze_collection_name, get_db

BASE_URL = "https://archive-api.open-meteo.com/v1/archive"

def fetch_weather(state, lat, lon):
    end_date = datetime.utcnow().date()
    start_date = end_date - timedelta(days=5 * 365)
    session = requests.Session()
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
        for attempt in range(4):
            try:
                response = session.get(BASE_URL, params=params, timeout=(10, 120))
                if response.status_code == 429:
                    retry_after = response.headers.get("Retry-After")
                    wait = 2 ** attempt
                    if retry_after and retry_after.isdigit():
                        wait = int(retry_after)
                    time.sleep(wait)
                    continue
                response.raise_for_status()
                data = response.json()
                break
            except requests.exceptions.RequestException:
                if attempt == 3:
                    raise
                time.sleep(2 ** attempt)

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
    db = get_db()
    collection_name = bronze_collection_name(state, date_range, "hourly_weather.csv")
    collection = db[collection_name]
    collection.delete_many({})
    batch = []
    batch_size = 5000
    for i, ts in enumerate(hourly["time"]):
        batch.append(
            {
                "state": state,
                "timestamp": ts,
                "temperature_2m": hourly["temperature_2m"][i],
                "humidity": hourly["relative_humidity_2m"][i],
                "wind_speed": hourly["wind_speed_10m"][i],
            }
        )
        if len(batch) >= batch_size:
            collection.insert_many(batch)
            batch.clear()
    if batch:
        collection.insert_many(batch)
