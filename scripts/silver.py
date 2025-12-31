
from pathlib import Path
import pandas as pd

EXPECTED_COLUMNS = [
    "state",
    "timestamp",
    "temperature_2m",
    "humidity",
    "wind_speed",
]

def flatten_hourly():
    frames = []
    bronze_root = Path("data") / "bronze"
    for path in bronze_root.rglob("hourly_weather.csv"):
        df = pd.read_csv(path)
        if not df.empty:
            frames.append(df)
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

    output_dir = Path("data") / "silver"
    output_dir.mkdir(parents=True, exist_ok=True)
    df.to_csv(output_dir / "hourly_weather.csv", index=False)
