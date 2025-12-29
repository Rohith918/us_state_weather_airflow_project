
import pandas as pd

from scripts.mongo_utils import get_db, gold_collection_name, silver_collection_name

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
