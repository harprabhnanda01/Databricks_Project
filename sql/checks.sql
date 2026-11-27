-- Run each query in the project schema after a successful live or sample load.
-- Sample baseline: 1 / 1 / 48 / 48.
SELECT (SELECT COUNT(*) FROM bronze_raw) AS bronze_captures,
       (SELECT COUNT(*) FROM silver_capture) AS silver_captures,
       (SELECT COUNT(*) FROM silver_hour) AS silver_hours,
       (SELECT COUNT(*) FROM gold_hourly) AS gold_hours;

-- Expect no rows. Checks the complete fact grain.
SELECT city_id, valid_at, COUNT(*) AS copies FROM gold_hourly
GROUP BY city_id, valid_at HAVING COUNT(*) > 1;

-- Expect zero rows missing a dimension or normalized source.
SELECT COUNT(*) AS orphan_facts
FROM gold_hourly f LEFT JOIN gold_location l ON l.city_id=f.city_id
LEFT JOIN gold_date d ON d.date_id=f.date_id
LEFT JOIN silver_hour h ON h.capture_id=f.capture_id AND h.valid_at=f.valid_at
WHERE l.city_id IS NULL OR d.date_id IS NULL OR h.capture_id IS NULL;

-- Trace one city's forecast revisions in retrieval order.
SELECT c.city_id, h.valid_at, c.captured_at, h.temp_c, c.capture_id
FROM silver_hour h JOIN silver_capture c ON c.capture_id=h.capture_id
WHERE c.city_id='chandigarh'
ORDER BY h.valid_at, c.captured_at DESC LIMIT 50;

