"""Capture a two-day UTC forecast from Open-Meteo. Python 3.10+."""
import argparse
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from http.client import HTTPException
import json
import logging
import math
from pathlib import Path
import random
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from uuid import uuid4

CITIES = {"chandigarh": ("Chandigarh", 30.7333, 76.7794),
          "delhi": ("New Delhi", 28.6139, 77.2090),
          "mumbai": ("Mumbai", 19.0760, 72.8777)}
METRICS = ("temperature_2m", "relative_humidity_2m", "precipitation")
LOG = logging.getLogger("weather")
UTC = timezone.utc


def validate(raw):
    data = json.loads(raw)
    if not isinstance(data, dict) or data.get("utc_offset_seconds") != 0:
        raise ValueError("Expected a UTC weather response")
    units = data.get("hourly_units", {})
    for key, unit in zip(("time", *METRICS), ("iso8601", "°C", "%", "mm")):
        if units.get(key) != unit:
            raise ValueError(f"Unexpected unit for {key}")
    hourly = data.get("hourly", {})
    times = hourly.get("time")
    if not isinstance(times, list) or not times or len(times) != len(set(times)):
        raise ValueError("Empty or duplicate forecast hours")
    for stamp in times:
        datetime.strptime(stamp, "%Y-%m-%dT%H:00")
    for key, (low, high) in zip(METRICS, [(-100, 70), (0, 100), (0, 2000)]):
        values = hourly.get(key)
        if not isinstance(values, list) or len(values) != len(times):
            raise ValueError(f"Array length mismatch for {key}")
        for value in values:
            if value is None:
                continue
            if type(value) not in (int, float) or not math.isfinite(value) or not low <= value <= high:
                raise ValueError(f"Invalid {key} value {value!r}")
    return data


def retry_after(header):
    if not header:
        return 0
    try:
        return max(0, int(header))
    except ValueError:
        try:
            return max(0, (parsedate_to_datetime(header) - datetime.now(UTC)).total_seconds())
        except (ValueError, TypeError, OverflowError):
            return 0


def fetch(city, attempts=4):
    _, lat, lon = CITIES[city]
    query = urlencode(dict(latitude=lat, longitude=lon, hourly=",".join(METRICS),
                           timezone="GMT", forecast_days=2))
    request = Request("https://api.open-meteo.com/v1/forecast?" + query,
                      headers={"User-Agent": "CourseWeatherMonitor/1.0"})
    for attempt in range(1, attempts + 1):
        delay = 0
        try:
            with urlopen(request, timeout=20) as response:
                raw = response.read()
            validate(raw)
            return raw
        except HTTPError as exc:
            delay = retry_after(exc.headers.get("Retry-After"))
            exc.close()
            if exc.code not in (408, 425, 429, 500, 502, 503, 504):
                raise
            problem = str(exc)
        except (URLError, TimeoutError, OSError, HTTPException, ValueError, TypeError, AttributeError) as exc:
            problem = f"{type(exc).__name__}: {exc}"
        if attempt == attempts or delay > 120:
            raise RuntimeError(f"{city}: stopped on attempt {attempt}: {problem}; retry-after={delay}")
        delay = max(delay, 2 ** (attempt - 1) + random.random())
        LOG.warning("%s attempt=%d error=%s retry_in=%.1fs", city, attempt, problem, delay)
        time.sleep(delay)


def capture(city, landing):
    raw = fetch(city)
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%S%fZ")
    target = Path(landing) / city / f"{stamp}_{uuid4().hex}.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("xb") as stream:
        stream.write(raw)
    target.with_suffix(".ready").write_text("complete", encoding="ascii")
    LOG.info("city=%s bytes=%d file=%s", city, len(raw), target)
    return target


def logging_setup():
    logging.Formatter.converter = time.gmtime
    logging.basicConfig(level=logging.INFO, format="%(asctime)sZ %(levelname)s %(message)s")
    LOG.setLevel(logging.INFO)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--cities", nargs="+", choices=CITIES, default=list(CITIES))
    p.add_argument("--landing", type=Path, default=Path("landing_zone"))
    args = p.parse_args()
    logging_setup()
    failed = False
    for city in dict.fromkeys(args.cities):
        try:
            capture(city, args.landing)
        except Exception:
            LOG.exception("Capture failed for %s", city)
            failed = True
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())

