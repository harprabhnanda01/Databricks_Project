# Weather Monitor
**Track B · Open-Meteo · Databricks · Weeks 4 and 5**

Which city has the highest forecast temperature, and how much precipitation is forecast for each UTC day? This project captures two-day hourly forecasts for Chandigarh, New Delhi and Mumbai. Its daily reporting view compares the latest forecast available for every city-hour.

## Week 4 | Run Python ingestion

From the extracted repository root, use Python 3.10 or later.

```sh
python -m pip install -r requirements.txt
python src/ingest.py --cities chandigarh
python -m unittest discover -s tests -v
python src/preview.py
```

Omit `--cities` to capture all three locations. Use `--landing PATH` to redirect output. A working internet connection is required for live mode. The script requests UTC temperature (°C), relative humidity (%) and precipitation (mm). It writes the original response bytes plus a completion marker to `landing_zone/<city>/`. Errors include the city and attempt. A 20-second timeout and four bounded attempts handle transport failures, invalid responses and transient HTTP errors. Backoff includes jitter. Retry-After supports seconds and HTTP dates. Delays over two minutes stop the run so it can be rescheduled. A permanent HTTP error fails the affected city immediately. The CLI processes remaining cities and exits nonzero if any failed.

The included Chandigarh JSON is a real Open-Meteo API response retrieved on 27 November 2026 and reformatted for readability. Its sample filename uses a nominal midnight UTC time. Future captures record the actual retrieval timestamp. `src/preview.py` runs the same reporting SELECT locally on this bundled snapshot using SQLite. The notebook runs the actual Delta pipeline.

## Week 5 | Run in Databricks

1. Put the extracted project at the root of a GitHub repository. In Databricks, create a Git folder pointing to it. Keep the notebook, src, sql and landing_zone directories together.
2. Open `Weather_Monitor.ipynb` in that folder. Choose Unity Catalog-enabled Python compute with Databricks Runtime 15.4 LTS or newer, or serverless notebook compute. Live mode needs outbound HTTPS to api.open-meteo.com. Use an existing catalog where you can create a schema, volume, tables and views. The default catalog is `workspace`. Change the catalog widget if your catalog has a different name.
3. Run the first code cell to initialize the widgets. Choose `sample` for a deterministic walkthrough and run all cells. This creates a separate schema ending in `_sample`. Expect one capture, 48 normalized hour rows, 48 Gold facts and two daily rows on the bundled data. The location dimension contains all three configured cities.
4. Select `live` and run all cells. This fetches fresh responses directly into a managed volume and writes Bronze, Silver and Gold Delta tables in the chosen project schema. With three complete 48-hour responses, a first live run produces 144 facts. Later runs overlap. The report shows each day represented in retained history.
5. To rerun transformations on existing live files without fetching, choose `replay`. Counts should stay constant if the landing files are unchanged. To reproduce the sample rerun, run sample mode again. The last cell displays the reporting layer. For a chart, add a bar visualization of high_c with utc_date on the x-axis and city_name as the series. In Databricks SQL select the same catalog and schema and run `sql/report.sql`.
6. For a managed job, use the included bundle from the project root. With the Databricks CLI installed and a browser-authenticated workspace profile, run the commands below. The job uses serverless jobs compute. For a workspace without serverless jobs, create a notebook task for the same notebook on your UC-enabled compute and set the same widget parameters. Set maximum concurrent runs to one.

```sh
databricks auth login --host https://YOUR-WORKSPACE-HOST
databricks bundle validate --var="catalog=workspace"
databricks bundle deploy --var="catalog=workspace"
databricks bundle run forecast --var="catalog=workspace"
```

## Grading map

| Requirement | File or evidence |
|---|---|
| API, exceptions, retries, timestamps, raw landing files | src/ingest.py and tests/test_ingest.py |
| Dependencies and sample | requirements.txt and landing_zone/chandigarh/ |
| Normalized model, star diagram and revision policy | docs/schemas.md |
| Delta table definitions | sql/create_tables.sql |
| Raw JSON to 3NF using PySpark | src/pipeline.py |
| Latest-hour fact, dimensions and daily view | sql/star.sql and sql/report.sql |
| Databricks job and notebook | databricks.yml and Weather_Monitor.ipynb |
| Five-minute live recording sequence | docs/recording.md |

**Scope.** This two-day classroom workload scans retained files on the driver, validates each payload, and distributes array expansion and table operations to Spark. Incomplete writes lack a .ready marker and are ignored. Invalid completed input stops the load with its path. Correct the source through a fresh capture and remove the invalid marker before replaying. Missing readings remain null; daily results include coverage counts. A daily precipitation sum should be interpreted as a full-day total only when 24 hours are present.

**Sources.** Weather data by Open-Meteo, used under CC BY 4.0. [Forecast API](https://open-meteo.com/en/docs) · [Attribution](https://open-meteo.com/en/terms) · [Unity Catalog volumes](https://docs.databricks.com/aws/en/volumes/volume-files)

