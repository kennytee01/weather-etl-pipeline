import sqlite3
import pandas as pd

conn = sqlite3.connect("weather_data.db")
df = pd.read_sql("SELECT * FROM weather_readings", conn)

dupes = df[df.duplicated(subset=["city", "recorded_at_utc"], keep=False)]
dupes = dupes.sort_values(["city", "recorded_at_utc"])
print(f"Duplicate rows found: {len(dupes)}")
print(dupes.to_string(index=False))

conn.close()