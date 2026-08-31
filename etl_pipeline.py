"""
Weather ETL Pipeline
Extracts live weather data from the OpenWeather API for Lagos, London, and
New York, transforms it into a clean structured format with Pandas, and
loads it into a SQLite database for analysis.

Run: python etl_pipeline.py
"""

import os
import sqlite3
from datetime import datetime, timezone

import requests
import pandas as pd
from dotenv import load_dotenv

# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------

load_dotenv()
API_KEY = os.getenv("OPENWEATHER_API_KEY")
BASE_URL = "https://api.openweathermap.org/data/2.5/weather"

CITIES = ["Lagos", "London", "New York", "Nairobi", "Tokyo", "Cairo"]

DB_PATH = "weather_data.db"
TABLE_NAME = "weather_readings"


# ---------------------------------------------------------------------------
# Extract
# ---------------------------------------------------------------------------

def extract_weather(city: str) -> dict | None:
    """Call the OpenWeather API for a single city and return the raw JSON.

    Returns None if the request fails, so one bad city does not crash the
    whole pipeline run.
    """
    params = {"q": city, "appid": API_KEY, "units": "metric"}

    try:
        response = requests.get(BASE_URL, params=params, timeout=10)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as error:
        print(f"Failed to fetch data for {city}: {error}")
        return None


def extract_all(cities: list[str]) -> list[dict]:
    """Loop through all cities and collect the raw API responses."""
    raw_results = []
    for city in cities:
        print(f"Extracting weather data for {city}...")
        data = extract_weather(city)
        if data is not None:
            raw_results.append(data)
    return raw_results


# ---------------------------------------------------------------------------
# Transform
# ---------------------------------------------------------------------------

def transform(raw_results: list[dict]) -> pd.DataFrame:
    """Flatten raw JSON responses into a clean, analysis-ready DataFrame."""
    rows = []

    for record in raw_results:
        rows.append({
            "city": record["name"],
            "country": record["sys"]["country"],
            "temperature_c": record["main"]["temp"],
            "feels_like_c": record["main"]["feels_like"],
            "humidity_pct": record["main"]["humidity"],
            "weather_condition": record["weather"][0]["main"],
            "weather_description": record["weather"][0]["description"],
            "wind_speed_ms": record["wind"]["speed"],
            "recorded_at_utc": datetime.fromtimestamp(
                record["dt"], tz=timezone.utc
            ).strftime("%Y-%m-%d %H:%M:%S"),
        })

    df = pd.DataFrame(rows)

    # Type safety, in case the API ever returns something unexpected
    numeric_cols = ["temperature_c", "feels_like_c", "humidity_pct", "wind_speed_ms"]
    df[numeric_cols] = df[numeric_cols].apply(pd.to_numeric, errors="coerce")

    return df


# ---------------------------------------------------------------------------
# Load
# ---------------------------------------------------------------------------

def load_to_sqlite(df: pd.DataFrame, db_path: str, table_name: str) -> None:
    """Append the transformed data into a SQLite database.

    Uses 'append' so the script can be re-run on a schedule (e.g. daily)
    to build up a time series, rather than overwriting history each time.
    """
    conn = sqlite3.connect(db_path)
    try:
        df.to_sql(table_name, conn, if_exists="append", index=False)
        print(f"Loaded {len(df)} rows into '{table_name}' in {db_path}")
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Basic Analysis
# ---------------------------------------------------------------------------

def basic_analysis(db_path: str, table_name: str) -> None:
    """Run a couple of simple SQL queries against the loaded data."""
    conn = sqlite3.connect(db_path)
    try:
        latest = pd.read_sql(
            f"""
            SELECT city, temperature_c, humidity_pct, weather_condition, recorded_at_utc
            FROM {table_name}
            ORDER BY recorded_at_utc DESC
            LIMIT {len(CITIES)}
            """,
            conn,
        )
        print("\nLatest readings:")
        print(latest.to_string(index=False))

        hottest = latest.loc[latest["temperature_c"].idxmax()]
        most_humid = latest.loc[latest["humidity_pct"].idxmax()]

        print(f"\nHottest city right now: {hottest['city']} ({hottest['temperature_c']}°C)")
        print(f"Most humid city right now: {most_humid['city']} ({most_humid['humidity_pct']}%)")
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def run_pipeline() -> None:
    if not API_KEY:
        raise RuntimeError(
            "OPENWEATHER_API_KEY not found. Make sure it is set in your .env file."
        )

    raw_results = extract_all(CITIES)
    if not raw_results:
        raise RuntimeError("No data extracted. Check your API key and internet connection.")

    clean_df = transform(raw_results)
    print("\nTransformed data:")
    print(clean_df.to_string(index=False))

    load_to_sqlite(clean_df, DB_PATH, TABLE_NAME)
    basic_analysis(DB_PATH, TABLE_NAME)


if __name__ == "__main__":
    run_pipeline()
