"""Offline preview of the daily Gold reporting SELECT on the included sample."""
import sqlite3
from pathlib import Path
from ingest import METRICS, validate

ROOT = Path(__file__).resolve().parents[1]


def preview():
    file = ROOT / "landing_zone/chandigarh/20261127T000000000000Z_133ad150a3274f35abaddb8913fdfe30.json"
    h = validate(file.read_bytes())["hourly"]
    db = sqlite3.connect(":memory:")
    db.executescript("""
        CREATE TABLE gold_location(city_id TEXT PRIMARY KEY, city_name TEXT);
        INSERT INTO gold_location VALUES('chandigarh','Chandigarh');
        CREATE TABLE gold_date(date_id INTEGER PRIMARY KEY, calendar_date TEXT);
        CREATE TABLE gold_hourly(city_id TEXT, valid_at TEXT, date_id INTEGER, temp_c REAL,
          humidity_pct REAL, rain_mm REAL, PRIMARY KEY(city_id,valid_at));
    """)
    for stamp, temp, humidity, rain in zip(h["time"], *(h[m] for m in METRICS)):
        day = stamp[:10]
        key = int(day.replace("-", ""))
        db.execute("INSERT OR IGNORE INTO gold_date VALUES(?,?)", (key, day))
        db.execute("INSERT INTO gold_hourly VALUES(?,?,?,?,?,?)", ("chandigarh", stamp, key, temp, humidity, rain))
    sql = (ROOT / "sql" / "star.sql").read_text().split("CREATE OR REPLACE VIEW daily_forecast AS")[1].strip().rstrip(";")
    result = db.execute(sql + " ORDER BY utc_date").fetchall()
    db.close()
    return result


if __name__ == "__main__":
    print("Chandigarh forecast | UTC | Open-Meteo")
    print("Date        Hours  High C   Low C   Rain mm   Mean RH %")
    for city, day, hours, valid_temp, high, low, valid_rain, rain, rh in preview():
        print(f"{day}  {hours:5}  {high:6}  {low:6}  {str(rain):>8}  {rh:10}")

