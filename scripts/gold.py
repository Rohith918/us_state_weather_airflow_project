
from pathlib import Path
import pandas as pd

def _load_silver_dataframe():
    path = Path("data") / "silver" / "hourly_weather.csv"
    if not path.exists():
        return pd.DataFrame()
    return pd.read_csv(path)


def _write_gold_csv(filename, df):
    output_dir = Path("data") / "gold"
    output_dir.mkdir(parents=True, exist_ok=True)
    df.to_csv(output_dir / filename, index=False)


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
    _write_gold_csv(daily_file, agg)

    today = pd.Timestamp.utcnow().date()
    week_start = today - pd.Timedelta(days=today.weekday())
    week_end = week_start + pd.Timedelta(days=6)
    weekly = agg[(agg["date"] >= week_start) & (agg["date"] <= week_end)]
    weekly_file = "weekly_state_weather.csv"
    _write_gold_csv(weekly_file, weekly)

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
    _write_gold_csv(monthly_file, monthly)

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
    _write_gold_csv(yearly_file, yearly)
