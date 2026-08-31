# weather-etl-pipeline
# Behind the Pipeline: What Six Cities Taught Me About Building Data Infrastructure
![Weather ETL Pipeline Overview](weather_analysis.png)

A few days ago, I sat down with a single question. If I wanted to know what was happening with the weather across six cities on three different continents, right now, and again tomorrow, and again next week, how would I actually build something that could answer that reliably, not just once, but every time I asked it.

That question is the real subject of this project. The weather itself is almost beside the point. What I actually built is a small piece of data infrastructure: a script that extracts live data from an external API, cleans and structures it, and loads it into a database designed to grow over time rather than get overwritten. This is the same problem every analyst eventually runs into. Data rarely arrives clean and ready. Before any dashboard or insight exists, someone has to build the pipeline that gets the data there in the first place.

I ran this pipeline across three separate days and collected readings for Lagos, London, New York, Nairobi, Tokyo, and Cairo. Along the way I found something I did not expect: a genuine cold and wet weather event on August 28, and a data quality issue in my own output that taught me more about API behavior than the weather did.

## Project Overview

This project is an ETL (Extract, Transform, Load) pipeline built in Python that pulls live weather data from the OpenWeather API for six cities, transforms the raw JSON into a clean structured dataset, and loads it into a SQLite database designed for repeated, cumulative collection rather than a single snapshot.

## Data Source

**OpenWeather Current Weather Data API** (free tier)
https://openweathermap.org/api

The API returns real-time weather observations per city, including temperature, humidity, wind speed, and general weather conditions. Data is refreshed by OpenWeather roughly every ten minutes per city on the free tier.

## What I Expected Going In

Going into this project, I assumed the hardest part would be the analysis. I have worked with static datasets for most of this internship, so I expected the real challenge to sit in what I did with the data once I had it, not in getting the data itself. I thought connecting to an API and pulling a JSON response would be the easy, almost mechanical part of the week.

I was wrong about where the difficulty actually sat, and that turned out to be the more useful lesson.

## Challenges Along the Way

The first challenge showed up before I wrote a single line of pipeline code. I generated an API key and expected it to work immediately. It did not. I got a 401 Invalid API Key error and assumed I had copied it wrong or written my request incorrectly. It took me a while to learn that a newly generated OpenWeather key can take anywhere from a few minutes to a couple of hours to activate on their end, even though the dashboard shows it as ready right away. I ended up using my default key, which was already active, and left the new one to activate in the background.

The second challenge was a small one that cost more time than it should have. My `.env` file kept getting renamed by Windows when I saved it, since Windows does not like filenames that start with a dot. My script kept failing with a "key not found" error even though I was certain I had entered the key correctly, because the file was not actually named `.env` at all. I had to rename it directly through Command Prompt to get Windows to accept the filename as I intended.

The third challenge came later, once I had already collected several days of data. I noticed duplicate rows in my database and my first instinct was that something in my script was broken, or that I should just delete the duplicates and move on. Instead, I checked whether the duplicate rows shared the exact same timestamp, and they did, every single time. That told me the duplication was not a bug in what I built. It was the API itself returning the same cached reading twice because I had run the script more than once within its own refresh window. I had not expected data quality issues to come from the source I was pulling from rather than from my own code, and figuring that out changed how I chose to handle it. I kept my raw data exactly as collected and only deduplicated at the point of analysis, so the log stays honest about what actually happened during collection.

## How I Approached It

Once I understood where the actual friction was, I stopped trying to fix problems by guessing and started verifying each one before acting on it. I did not delete the duplicate rows the moment I saw them. I checked the underlying timestamps first, because I wanted to know whether I was looking at a mistake or a pattern, and those require different responses. I did not assume my script was broken every time something did not work. Sometimes the account needed time, sometimes the operating system was quietly renaming a file behind my back.

The pattern I noticed by the end was that most of what went wrong in this project was invisible until I went looking for it. The API key looked fine in the dashboard. The file looked like `.env` in File Explorer. The duplicate rows looked like an error until I checked the actual data behind them. Working through this taught me to verify assumptions against the underlying data rather than against how something appears on the surface, which is a habit I expect to carry into every future project, not just this one.

## Cities Tracked

Lagos, London, New York, Nairobi, Tokyo, Cairo

I chose this spread deliberately rather than picking six cities at random. It covers tropical, temperate, continental, and arid climates across four continents, which meant the comparison analysis would show real variation instead of six cities reporting nearly identical numbers.

## ETL Process

**Extract**
The script calls the OpenWeather Current Weather Data endpoint once per city, using an API key stored in a `.env` file and never hardcoded in the script. If a single city's request fails, the script logs the failure and continues rather than crashing the entire run, so one bad API call does not cost an entire collection cycle.

**Transform**
Each raw JSON response is flattened into a single row containing city, country, temperature in Celsius, feels-like temperature, humidity percentage, weather condition, weather description, wind speed, and a UTC timestamp of when the observation was recorded. All numeric fields are explicitly cast using Pandas to guard against unexpected API response types.

**Load**
Transformed data is appended to a SQLite database (`weather_data.db`) using an append rather than overwrite strategy. This was a deliberate design decision. A pipeline that overwrites its own history on every run cannot support trend analysis. Appending means every run adds to a growing dataset instead of replacing the last one.

## Data Quality Finding

After running the pipeline across three days, a duplicate check on `(city, recorded_at_utc)` surfaced 12 duplicate rows out of 37 total. I did not assume these were a bug in my script. Instead I checked whether the duplicate timestamps were identical down to the second, which they were, in every case.

This confirmed the duplicates were not a script error but a known characteristic of the OpenWeather free tier: if two extraction runs land within the same ten-minute refresh window, the API returns the same cached observation twice. Rather than deleting rows from the raw log and losing an honest record of every extraction attempt, I kept the raw table intact and deduplicated only at the analysis layer, on `(city, recorded_at_utc)`. This left 25 unique observations for analysis out of 37 total rows collected.

## Key Findings

Collection spanned three separate days: August 25, August 28, and August 31, 2026.

The most notable pattern appeared on August 28, when Nairobi, London, and New York all recorded a distinct cool, wet shift on the same day. Nairobi dropped to 11.6°C with 94% humidity, well below its readings on the surrounding days. New York recorded moderate rain with 88% humidity in the same window. Cairo, by contrast, stayed consistently hot and dry across all three collection days, never dropping below roughly 27°C.

This is a small but real example of what a pipeline like this is for. A single snapshot would have shown six cities with six temperatures. A pipeline that runs repeatedly over time is what surfaces an actual weather event.

## Tools Used

- Python
- Requests (API calls)
- Pandas (data transformation)
- SQLite (storage)
- python-dotenv (secure API key management)

## Steps Taken

1. Set up an OpenWeather account and generated an API key
2. Built the extract function with per-city error handling
3. Built the transform function to flatten and type-cast the API response
4. Built the load function using an append strategy to SQLite
5. Ran the pipeline manually across three separate days to simulate a real collection schedule
6. Ran a duplicate check on the accumulated data and diagnosed the cause before deciding how to handle it
7. Queried the cleaned data to identify the key weather pattern above

## How to Run This Project

1. Clone this repository
2. Install dependencies: `pip install requests pandas python-dotenv`
3. Create a `.env` file in the project root containing: `OPENWEATHER_API_KEY=your_key_here`
4. Run the pipeline: `python etl_pipeline.py`
5. Each run appends new readings to `weather_data.db`. Running it on a schedule (daily or hourly, via Task Scheduler or cron) would continue building the time series without any further manual steps.

## Files in This Repository

- `etl_pipeline.py` — the full extract, transform, load, and basic analysis pipeline
- `weather_data.db` — SQLite database of collected readings
- `.env.example` — template for the required API key file (actual `.env` is not committed)
- `.gitignore` — excludes `.env` and the database file's local cache artifacts from version control

## What This Project Demonstrates

Building this pipeline was less about weather and more about a habit every analyst needs: designing for repeatability from the start, rather than writing a script that only works once. The append-based load strategy, the per-city error handling, and the decision to diagnose rather than silently delete the duplicate rows are the parts of this project I would point to first in an interview, not the temperature readings themselves.
