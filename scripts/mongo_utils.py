import os
import re
from pathlib import Path

from pymongo import MongoClient


def get_db():
    uri = os.getenv("MONGO_URI", "mongodb+srv://RohithN918:RohithN918@open-meteo-data.alecenm.mongodb.net/db")
    db_name = os.getenv("MONGO_DB", "db")
    client = MongoClient(uri)
    return client[db_name]


def _normalize_collection_name(name):
    normalized = re.sub(r"[^A-Za-z0-9]+", "_", name).strip("_")
    return normalized.lower()


def bronze_collection_name(state, date_range, filename):
    stem = Path(filename).stem
    return _normalize_collection_name(f"bronze_state_{state}_date_{date_range}_{stem}")


def silver_collection_name(filename):
    stem = Path(filename).stem
    return _normalize_collection_name(f"silver_{stem}")


def gold_collection_name(filename):
    stem = Path(filename).stem
    return _normalize_collection_name(f"gold_{stem}")
