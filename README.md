# Weather Data Pipeline

Fetches 7 days of hourly weather data (temperature, precipitation, windspeed) for
Zurich, London, and New York from the free [Open-Meteo API](https://open-meteo.com),
cleans it, saves it to CSV, and prints a few insights.

## Run

```bash
pip install -r requirements.txt
python fetch_weather.py
```

## Design choices

- **One request per city.** Cities are fetched individually rather than in a single request, which the API also supports. In a batched response, cities can only be identified by request order rather than by name, which invites bugs and complicates debugging of bad requests or bad data.
- **Timezone = UTC.** All cities are fetched in UTC so the "coldest hour across all
  cities" compares timestamps on the same clock instead of mixing local times.
- **Retries with exponential backoff.** Errors like 5xx, 429 rate-limiting or network error retry up to 3 times; and client errors (4xx) fail fast so they can be fixed quickly instead of waiting.
- **Cleaning.** time is parsed to datetime and all numeric columns are coerced with errors="coerce". Rows missing time or temperature_2m are dropped, since both are keys for our insights, and the dropped count is logged. Missing precipitation is filled with 0 (no data means no rain). And wind_speed_10m is renamed to windspeed_10m for for consistency with the Technical Assignment document.
- **Fail-fast on city failure.** If any city can't be fetched after retries, the script exits without writing a partial CSV. Since the script is fast to run, a clean rerun is preferable to a partial result—and with retries in place, this should rarely happen anyway.

## What I'd improve with more time

Add lightweight tests (e.g. mock the API response and assert the cleaning logic), and use structured logging instead of print.

## Analysis

**1. LLM usage.** I wrote the code using Copilot's inline suggestions in VS Code, and asked Claude when I forgot specific functions. I also used Claude to review my code and improve the phrasing in this README. I followed its suggestion to add more detailed error handling, but rejected the change to return partial results. Once all changes were complete, I ran the script manually and confirmed the results were correct.

**2. Is average temperature a good summary metric?** Only partially. A 7-day mean hides the daily min/max swing, variance, and trends, so two cities can share the same mean while one is mild and the other swings between extremes. It would be better paired with min/max and standard deviation. 

**3. The city choice.** Reasonable for a demo, but all three are temperate Northern-Hemisphere cities at similar latitudes. Adding a tropical or Southern-Hemisphere city (e.g. Singapore, Sydney) would make the comparison more interesting.

**4. Displaying results.** A small table for the per-city aggregates. For the hourly series, I'd use a line graph (temperature over time, one line per city), since the story is the daily cycle and trends. A map would be overkill for just three cities.

**5. If one city's API call fails.** It depends on the requirements. For this job I chose fail-fast: retries already cover transient blips, the run is cheap to repeat, and an incomplete CSV is useless for full insights. If the dataset were large and slow to fetch, or partial results were acceptable, I'd instead collect failures into a list, write whatever succeeded to the CSV, and note which cities were skipped when reporting the insights.

**6. Running it daily.** Schedule it with cron (or Airflow / a cloud scheduler if already available in the company). I'd add: write dated output files (or an append with a run-date column) instead of overwriting, so history is preserved; plus logging and alerting on failure.

**7. If this were customer data.** Much more care around privacy and correctness. First, document where the data comes from, what it's used for, and which columns contain PII. Before validation, drop unused columns, hash sensitive columns we need to retain, and mask data we need to display. During validation—unlike weather data—we should check the format of fields like phone numbers and emails. For rows that fail processing, we can't just dropna customers; we should quarantine and investigate them, since they may relate to real business or deals. Finally, once processing is done, we need to control access to the data.


