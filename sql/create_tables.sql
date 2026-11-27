CREATE TABLE IF NOT EXISTS bronze_raw (capture_id STRING NOT NULL, city_id STRING NOT NULL, captured_at TIMESTAMP NOT NULL, payload STRING NOT NULL) USING DELTA;
CREATE TABLE IF NOT EXISTS silver_location (city_id STRING NOT NULL, city_name STRING, latitude DOUBLE, longitude DOUBLE) USING DELTA;
CREATE TABLE IF NOT EXISTS silver_capture (capture_id STRING NOT NULL, city_id STRING NOT NULL, captured_at TIMESTAMP NOT NULL) USING DELTA;
CREATE TABLE IF NOT EXISTS silver_hour (capture_id STRING NOT NULL, valid_at TIMESTAMP NOT NULL, temp_c DOUBLE, humidity_pct DOUBLE, rain_mm DOUBLE) USING DELTA;
CREATE TABLE IF NOT EXISTS gold_location (city_id STRING NOT NULL, city_name STRING, latitude DOUBLE, longitude DOUBLE) USING DELTA;
CREATE TABLE IF NOT EXISTS gold_date (date_id INT NOT NULL, calendar_date DATE, month_number INT, year_number INT) USING DELTA;
CREATE TABLE IF NOT EXISTS gold_hourly (city_id STRING NOT NULL, valid_at TIMESTAMP NOT NULL, date_id INT, capture_id STRING, temp_c DOUBLE, humidity_pct DOUBLE, rain_mm DOUBLE) USING DELTA;

