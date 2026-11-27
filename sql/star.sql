MERGE INTO gold_location t USING silver_location s ON t.city_id=s.city_id
WHEN MATCHED THEN UPDATE SET * WHEN NOT MATCHED THEN INSERT *;

MERGE INTO gold_date t USING (
  SELECT DISTINCT CAST(date_format(valid_at,'yyyyMMdd') AS INT) date_id,
         to_date(valid_at) calendar_date, month(valid_at) month_number, year(valid_at) year_number
  FROM silver_hour
) s ON t.date_id=s.date_id WHEN NOT MATCHED THEN INSERT *;

MERGE INTO gold_hourly t USING (
  SELECT city_id, valid_at, CAST(date_format(valid_at,'yyyyMMdd') AS INT) date_id,
         capture_id, temp_c, humidity_pct, rain_mm FROM (
    SELECT c.city_id, h.*, row_number() OVER (
      PARTITION BY c.city_id,h.valid_at ORDER BY c.captured_at DESC,c.capture_id DESC
    ) AS revision_rank
    FROM silver_hour h JOIN silver_capture c ON c.capture_id=h.capture_id
  ) ranked WHERE revision_rank=1
) s ON t.city_id=s.city_id AND t.valid_at=s.valid_at
WHEN MATCHED AND t.capture_id <> s.capture_id THEN UPDATE SET *
WHEN NOT MATCHED THEN INSERT *;

CREATE OR REPLACE VIEW daily_forecast AS
SELECT l.city_name, d.calendar_date AS utc_date,
       COUNT(*) AS forecast_hours,
       COUNT(f.temp_c) AS temperature_hours,
       ROUND(MAX(f.temp_c), 1) AS high_c,
       ROUND(MIN(f.temp_c), 1) AS low_c,
       COUNT(f.rain_mm) AS precipitation_hours,
       CASE WHEN COUNT(f.rain_mm) = COUNT(*) THEN ROUND(SUM(f.rain_mm), 2) END AS rain_mm,
       ROUND(AVG(f.humidity_pct), 1) AS mean_humidity_pct
FROM gold_hourly f
JOIN gold_location l ON f.city_id = l.city_id
JOIN gold_date d ON f.date_id = d.date_id
GROUP BY l.city_name, d.calendar_date;

