
import pandas as pd

from scripts.mongo_utils import get_db, silver_collection_name

EXPECTED_COLUMNS = [
    "state",
    "timestamp",
    "temperature_2m",
    "humidity",
    "wind_speed",
]

def flatten_hourly():
    frames = []
    db = get_db()
    for name in db.list_collection_names():
        if name.startswith("bronze_state_") and name.endswith("_hourly_weather"):
            collection = db[name]
            docs = list(collection.find({}, {"_id": 0}))
            if docs:
                frames.append(pd.DataFrame(docs))
    if not frames:
        return
    df = pd.concat(frames, ignore_index=True)
    missing_cols = [col for col in EXPECTED_COLUMNS if col not in df.columns]
    for col in missing_cols:
        df[col] = pd.NA
    df = df[EXPECTED_COLUMNS]

    df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce", utc=True)
    for col in ["temperature_2m", "humidity", "wind_speed"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    for col in ["temperature_2m", "humidity", "wind_speed"]:
        if df[col].isna().any():
            df[col] = df[col].fillna(df[col].mean())

    if df["state"].isna().any():
        df["state"] = df["state"].fillna("unknown")

    collection_name = silver_collection_name("hourly_weather.csv")
    collection = db[collection_name]
    collection.delete_many({})
    records = df.to_dict(orient="records")
    if records:
        collection.insert_many(records)
