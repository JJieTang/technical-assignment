"""Fetch and preprocess weather data for 3 cities using Open-Meteo API with retries and error handling, save to CSV and generate insights."""

import requests
import pandas as pd
import time
import sys

MAX_TRIES = 3
BACKOFF_FACTOR = 2

CITIES = {
    "Zurich": (47.38, 8.54),
    "London": (51.51, -0.13),
    "New York": (40.71, -74.01),
}
HOURLY_VARS = ["temperature_2m", "precipitation", "wind_speed_10m"]
URL = "https://api.open-meteo.com/v1/forecast"

OUTPUT_FILE = "weather_data.csv"

def fetch_data(name, coords):
    """Fetch hourly weather data for a city using Open-Meteo API with retries and error handling."""
    params = {
    "latitude": coords[0],
    "longitude": coords[1],
    "hourly": ",".join(HOURLY_VARS),
    "forecast_days": 7,
    "timezone": "UTC",
    }
    for attempt in range(MAX_TRIES):
        try:
            response = requests.get(URL, params=params, timeout=30)
            response.raise_for_status()
            hourly = response.json()["hourly"]

            if not hourly:
                raise ValueError("No hourly data found")
            
            df = pd.DataFrame(hourly)
            df.insert(0, "city", name)
            return df
        except requests.exceptions.HTTPError as e:
            status_code = e.response.status_code
            if 400 <= status_code < 500 and status_code != 429:
                raise Exception(f"Bad request for {name}: {e}") from e
            print(f"{name}: HTTP {status_code}, retrying ({attempt + 1}/{MAX_TRIES})")
        except requests.exceptions.RequestException as e:
            print(f"{name}: network error, retrying ({attempt + 1}/{MAX_TRIES})")
        except (ValueError, KeyError) as e:
            raise Exception(f"Bad data for {name}: {e}") from e
        
        if attempt < MAX_TRIES - 1:
            time.sleep(BACKOFF_FACTOR ** attempt)

    raise Exception(f"Failed to fetch data for {name} after {MAX_TRIES} attempts")
            



def clean_data(df):
    """Clean the fetched weather data."""
    df['time'] = pd.to_datetime(df['time'], errors='coerce')
    for col in HOURLY_VARS:
        df[col] = pd.to_numeric(df[col], errors='coerce')
    before_rows = len(df)
    dropped = df.dropna(subset=['time', 'temperature_2m']).reset_index(drop=True)
    if len(dropped) < before_rows:
        print(f"Dropped {before_rows - len(dropped)} rows due to missing time or temperature")
    dropped['precipitation'] = dropped['precipitation'].fillna(0)
    dropped = dropped.rename(columns={'wind_speed_10m': 'windspeed_10m'})
    return dropped



def main():
    frames = []
    for name, coords in CITIES.items():
        try:
            frame = clean_data(fetch_data(name, coords))
        except Exception as e:
            print(f"Failed to fetch data for {name}: {e}")
            sys.exit(f"Failed to fetch data for: {name}")
        frames.append(frame)

    result = pd.concat(frames, ignore_index=True)
    result.to_csv(OUTPUT_FILE, index=False)
    print(f"{len(result)} lines of data saved to {OUTPUT_FILE}")

    # --- Insights ---
    # average temperature
    print("Average Temperature by City:")
    print(result.groupby("city")["temperature_2m"].mean().round(2).to_string(), "\n")

    # total precipitation
    print("Total Precipitation by City:")
    print(result.groupby("city")["precipitation"].sum().round(2).to_string(), "\n")

    # coldest hour
    print("Coldest Hour of all Cities:")
    coldest = result.loc[result["temperature_2m"].idxmin()]
    print(coldest[["city", "time", "temperature_2m"]].to_string(), "\n")


if __name__ == "__main__":
    main()