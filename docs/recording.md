# Five-minute submission recording

Prepare compute and open the job, notebook, Catalog Explorer and report tabs before recording. Keep credentials out of frame. Start a fresh live capture on camera. During startup show the ingestion code and schema diagrams. If compute takes longer than the allotted segment, trim the wait and retain both start and completion evidence.

| Time | Show | Explain |
|---|---|---|
| 0:00–0:35 | Project README and city configuration | “I chose Track B to compare two days of hourly forecasts across Chandigarh, New Delhi and Mumbai. The analytical grain is one city and one UTC hour.” |
| 0:35–1:25 | Run live mode. Show the request parameters, timestamped logs and one newly landed file | Point to the same array position in time, temperature and precipitation. Show the completion marker. Explain 429, Retry-After, backoff and the 20-second timeout. |
| 1:25–2:15 | Job run, volume and bronze_raw payload | Show the actual run ID and successful task status. Explain how retaining raw JSON lets you replay a transformation. |
| 2:15–3:05 | Silver diagram and populated location, capture and hour tables | Pick one capture ID. Follow its first time and temperature from Bronze to the matching Silver row. Show how a city appears once in the location table. |
| 3:05–4:00 | Gold diagram, gold_hourly and replay | Show two captures of one city-hour if available. Point out the latest retrieval wins. Replay unchanged inputs and compare fact counts. |
| 4:00–5:00 | daily_forecast table or chart | Read an actual city, date, high and rain total from the current run. Show forecast_hours and precipitation_hours before describing a full-day total. End on the result. |

The companion walkthrough uses the bundled real API sample and local report. Record the live Databricks segments in your own workspace for grading.

