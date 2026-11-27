# Weather Monitor data model

## Silver • normalized capture history

```mermaid
erDiagram
    SILVER_LOCATION ||--o{ SILVER_CAPTURE : receives
    SILVER_CAPTURE ||--|{ SILVER_HOUR : contains
    SILVER_LOCATION {
        string city_id PK
        string city_name
        double latitude
        double longitude
    }
    SILVER_CAPTURE {
        string capture_id PK
        string city_id FK
        timestamp captured_at
    }
    SILVER_HOUR {
        string capture_id PK,FK
        timestamp valid_at PK
        double temp_c
        double humidity_pct
        double rain_mm
    }
```

A location stores requested coordinates. Open-Meteo may return a nearby model grid point, preserved in Bronze. Capture metadata depends on the capture identifier. Each hourly measure depends on the entire (capture, valid hour) key. City names and coordinates occur once in the location entity.

## Gold • latest forecast per city and UTC hour

```mermaid
erDiagram
    GOLD_LOCATION ||--o{ GOLD_HOURLY : describes
    GOLD_DATE ||--o{ GOLD_HOURLY : groups
    GOLD_LOCATION {
        string city_id PK
        string city_name
        double latitude
        double longitude
    }
    GOLD_DATE {
        int date_id PK
        date calendar_date
        int month_number
        int year_number
    }
    GOLD_HOURLY {
        string city_id PK,FK
        timestamp valid_at PK
        int date_id FK
        string capture_id
        double temp_c
        double humidity_pct
        double rain_mm
    }
```

Capture ID in the fact is a lineage reference. Date is UTC and uses a YYYYMMDD integer key. The report joins both dimensions. Daily highs and lows are extrema across available temperatures. Daily precipitation totals are blank when any included hourly precipitation value is missing. The coverage columns distinguish incomplete days. Capture time indicates retrieval, not the model's issuance time.

## Replay and corrections

Each API response is a separate capture. The immutable capture filename contains UTC retrieval time and a random UUID. The sample uses a nominal midnight timestamp because only its retrieval date was recorded. The .ready marker publishes a completed file. Jobs skip interrupted writes. Bronze merges by city and capture filename. Silver stores every capture once, including repeated values from newly fetched responses. Gold ranks every revision of a city-hour by retrieval time, then capture ID, including older captures loaded out of order. A newer null supersedes an older value and remains missing. The job permits one writer at a time. Delta commits each table separately. Rerunning after a partial failure rebuilds missing downstream rows from retained history. Keep the landing files immutable and run replay after a failed transform.

