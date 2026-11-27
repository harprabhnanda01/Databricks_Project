import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
from urllib.error import HTTPError

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import ingest

RAW = (ROOT / "landing_zone/chandigarh/20261127T000000000000Z_133ad150a3274f35abaddb8913fdfe30.json").read_bytes()


class IngestionTests(unittest.TestCase):
    def test_capture_preserves_response(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(ingest, "urlopen", return_value=io.BytesIO(RAW)) as call:
            result = ingest.capture("chandigarh", folder)
            self.assertEqual(result.read_bytes(), RAW)
            self.assertTrue(result.with_suffix(".ready").is_file())
            self.assertEqual(call.call_args.kwargs["timeout"], 20)

    def test_rate_limit_and_timeout_recover(self):
        limited = HTTPError("test", 429, "rate limit", {"Retry-After":"7"}, None)
        with patch.object(ingest, "urlopen", side_effect=[limited, TimeoutError(), io.BytesIO(RAW)]), patch.object(ingest.time, "sleep") as sleep:
            self.assertEqual(ingest.fetch("delhi"), RAW)
            self.assertEqual(sleep.call_count, 2)
            self.assertGreaterEqual(sleep.call_args_list[0].args[0], 7)

    def test_bad_request_does_not_retry(self):
        with patch.object(ingest, "urlopen", side_effect=HTTPError("test", 400, "bad", {}, None)) as call:
            with self.assertRaises(HTTPError):
                ingest.fetch("mumbai")
            self.assertEqual(call.call_count, 1)

    def test_invalid_response_cannot_publish(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(ingest, "urlopen", side_effect=lambda *a, **k: io.BytesIO(b"broken")), patch.object(ingest.time, "sleep") as sleep:
            with self.assertRaises(RuntimeError):
                ingest.capture("delhi", folder)
            self.assertFalse(list(Path(folder).rglob("*.ready")))
            self.assertEqual(sleep.call_count, 3)

    def test_invalid_arrays(self):
        for key, value in [("temperature_2m", [2]), ("relative_humidity_2m", [101]*48), ("time", ["2026-11-27T00:00"]*48)]:
            with self.subTest(key=key):
                sample = json.loads(RAW)
                sample["hourly"][key] = value
                with self.assertRaises(ValueError):
                    ingest.validate(json.dumps(sample))

    def test_missing_measure_is_preserved(self):
        sample = json.loads(RAW)
        sample["hourly"]["precipitation"][0] = None
        self.assertIsNone(ingest.validate(json.dumps(sample))["hourly"]["precipitation"][0])

