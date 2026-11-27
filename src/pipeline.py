"""Small-course-volume batch pipeline. Run from the repository notebook."""
from datetime import datetime, timezone
from pathlib import Path
import re

from pyspark.sql import functions as F
from ingest import CITIES, validate

ROOT = Path(__file__).resolve().parents[1]


def run_sql(spark, filename):
    for statement in (ROOT / "sql" / filename).read_text(encoding="utf-8").split(";"):
        if statement.strip():
            spark.sql(statement)


def merge(spark, table, frame, keys):
    frame.createOrReplaceTempView("weather_batch")
    match = " AND ".join(f"t.{key}=s.{key}" for key in keys)
    spark.sql(f"MERGE INTO {table} t USING weather_batch s ON {match} "
              "WHEN NOT MATCHED THEN INSERT *")


def load(spark, landing):
    files = [p for p in sorted(Path(landing).glob("*/*.json")) if p.with_suffix(".ready").exists()]
    if not files:
        raise ValueError(f"No completed JSON captures in {landing}")
    captures = []
    for path in files:
        city = path.parent.name
        if city not in CITIES:
            raise ValueError(f"Unknown city: {path}")
        stamp, token = path.stem.split("_")
        if not re.fullmatch(r"[0-9a-f]{32}", token):
            raise ValueError(f"Invalid capture ID: {path}")
        captured = datetime.strptime(stamp, "%Y%m%dT%H%M%S%fZ").replace(tzinfo=timezone.utc)
        raw = path.read_text(encoding="utf-8")
        try:
            validate(raw)
        except Exception as exc:
            raise ValueError(f"Invalid forecast in {path}: {exc}") from exc
        captures.append((city + "/" + path.stem, city, captured, raw))
    batch = spark.createDataFrame(captures, "capture_id string, city_id string, captured_at timestamp, payload string")
    merge(spark, "bronze_raw", batch, ["capture_id"])
    bronze = spark.table("bronze_raw")
    cities = [(city, *info) for city, info in CITIES.items()]
    location = spark.createDataFrame(cities, "city_id string, city_name string, latitude double, longitude double")
    merge(spark, "silver_location", location, ["city_id"])
    merge(spark, "silver_capture", bronze.select("capture_id", "city_id", "captured_at"), ["capture_id"])
    schema = "hourly struct<time:array<string>,temperature_2m:array<double>,relative_humidity_2m:array<double>,precipitation:array<double>>"
    hours = bronze.select("capture_id", F.from_json("payload", schema).getField("hourly").alias("h"))
    aligned = hours.select("capture_id", "h.*").select("capture_id", F.explode(
        F.arrays_zip("time", "temperature_2m", "relative_humidity_2m", "precipitation")).alias("v"))
    clean = aligned.selectExpr("capture_id", "cast(v.time as timestamp) valid_at",
                               "v.temperature_2m temp_c", "v.relative_humidity_2m humidity_pct",
                               "v.precipitation rain_mm")
    merge(spark, "silver_hour", clean, ["capture_id", "valid_at"])
    run_sql(spark, "star.sql")
    facts = spark.table("gold_hourly")
    n = facts.count()
    expected = spark.sql("SELECT DISTINCT c.city_id,h.valid_at FROM silver_hour h JOIN silver_capture c USING(capture_id)").count()
    if not n or n != expected or n != facts.select("city_id", "valid_at").distinct().count():
        raise ValueError(f"Gold grain check failed: {n} rows for {expected} forecast hours")
    return n

