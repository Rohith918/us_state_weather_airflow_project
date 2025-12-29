
import os
from pathlib import Path
import tempfile

import pandas as pd
import requests

from scripts.mongo_utils import get_db, gold_collection_name, silver_collection_name

VECEL_BLOB_UPLOAD_BASE_URL = os.getenv(
    "BLOB_UPLOAD_BASE_URL",
    "https://blob.vercel-storage.com",
)
VECEL_BLOB_PUBLIC_BASE_URL = os.getenv(
    "BLOB_PUBLIC_BASE_URL",
    "https://mewmco8dma0rlvkg.public.blob.vercel-storage.com",
)


def _blob_prefix():
    prefix = os.getenv("BLOB_PREFIX", "gold/")
    if prefix and not prefix.endswith("/"):
        prefix += "/"
    return prefix


def _add_random_suffix_header_value():
    val = os.getenv("BLOB_ADD_RANDOM_SUFFIX", "false").strip().lower()
    if val in {"1", "true", "yes", "y"}:
        return "1"
    return "0"


def upload_to_vercel_blob(local_path):
    token = os.getenv("BLOB_READ_WRITE_TOKEN")
    if not token:
        print("Vercel Blob upload skipped: BLOB_READ_WRITE_TOKEN not set.")
        return
    blob_path = f"{_blob_prefix()}{Path(local_path).name}"
    url = f"{VECEL_BLOB_UPLOAD_BASE_URL}/{blob_path}"
    headers = {
        "Authorization": f"Bearer {token}",
        "x-vercel-blob-content-type": "text/csv",
        "x-vercel-blob-add-random-suffix": _add_random_suffix_header_value(),
    }
    with open(local_path, "rb") as f:
        response = requests.put(url, data=f, headers=headers, timeout=(10, 120))
    response.raise_for_status()
    public_url = f"{VECEL_BLOB_PUBLIC_BASE_URL}/{blob_path}"
    print(
        f"Uploaded {Path(local_path).name} to {url} (status {response.status_code}). "
        f"Public URL: {public_url}"
    )


def _load_silver_dataframe():
    db = get_db()
    collection_name = silver_collection_name("hourly_weather.csv")
    collection = db[collection_name]
    docs = list(collection.find({}, {"_id": 0}))
    if not docs:
        return pd.DataFrame()
    return pd.DataFrame(docs)


def _write_gold_collection(filename, df):
    db = get_db()
    collection_name = gold_collection_name(filename)
    collection = db[collection_name]
    collection.delete_many({})
    records = df.to_dict(orient="records")
    if records:
        collection.insert_many(records)


def _upload_gold_dataframe(filename, df):
    if df.empty:
        return
    with tempfile.NamedTemporaryFile(
        mode="w", delete=False, prefix=Path(filename).stem + "_", suffix=".csv"
    ) as f:
        df.to_csv(f.name, index=False)
        temp_path = Path(f.name)
    try:
        upload_to_vercel_blob(temp_path)
    finally:
        temp_path.unlink(missing_ok=True)


def daily_summary():
    df = _load_silver_dataframe()
    if df.empty:
        return
    df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce", utc=True)
    df["date"] = df["timestamp"].dt.date
    agg = df.groupby(["state", "date"]).agg(
        avg_temp=("temperature_2m", "mean"),
        min_temp=("temperature_2m", "min"),
        max_temp=("temperature_2m", "max"),
        avg_wind=("wind_speed", "mean"),
        min_wind=("wind_speed", "min"),
        max_wind=("wind_speed", "max"),
        avg_humidity=("humidity", "mean"),
        min_humidity=("humidity", "min"),
        max_humidity=("humidity", "max"),
    ).reset_index()
    daily_file = "daily_state_weather.csv"
    _write_gold_collection(daily_file, agg)

    today = pd.Timestamp.utcnow().date()
    week_start = today - pd.Timedelta(days=today.weekday())
    week_end = week_start + pd.Timedelta(days=6)
    weekly = agg[(agg["date"] >= week_start) & (agg["date"] <= week_end)]
    weekly_file = "weekly_state_weather.csv"
    _write_gold_collection(weekly_file, weekly)

    df["year"] = df["timestamp"].dt.year
    df["month"] = df["timestamp"].dt.month
    monthly = df.groupby(["state", "year", "month"]).agg(
        avg_temp=("temperature_2m", "mean"),
        min_temp=("temperature_2m", "min"),
        max_temp=("temperature_2m", "max"),
        avg_wind=("wind_speed", "mean"),
        min_wind=("wind_speed", "min"),
        max_wind=("wind_speed", "max"),
        avg_humidity=("humidity", "mean"),
        min_humidity=("humidity", "min"),
        max_humidity=("humidity", "max"),
    ).reset_index()
    monthly_file = "monthly_state_weather.csv"
    _write_gold_collection(monthly_file, monthly)

    yearly = df.groupby(["state", "year"]).agg(
        avg_temp=("temperature_2m", "mean"),
        min_temp=("temperature_2m", "min"),
        max_temp=("temperature_2m", "max"),
        avg_wind=("wind_speed", "mean"),
        min_wind=("wind_speed", "min"),
        max_wind=("wind_speed", "max"),
        avg_humidity=("humidity", "mean"),
        min_humidity=("humidity", "min"),
        max_humidity=("humidity", "max"),
    ).reset_index()
    yearly_file = "yearly_state_weather.csv"
    _write_gold_collection(yearly_file, yearly)

    for filename, frame in [
        (daily_file, agg),
        (weekly_file, weekly),
        (monthly_file, monthly),
        (yearly_file, yearly),
    ]:
        _upload_gold_dataframe(filename, frame)
