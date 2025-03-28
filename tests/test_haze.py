import io
import json
import sys
import unittest
from contextlib import redirect_stdout, redirect_stderr
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from haze import aqi, client  # noqa: E402
from haze.__main__ import main  # noqa: E402

SAMPLE = json.loads((ROOT / "docs" / "sample.json").read_text())


class Aqi(unittest.TestCase):
    def test_epa_breakpoints(self):
        # endpoints of the EPA PM2.5 table map exactly to the index breakpoints
        self.assertEqual(aqi.pm25_aqi(0.0), 0)
        self.assertEqual(aqi.pm25_aqi(9.0), 50)
        self.assertEqual(aqi.pm25_aqi(35.4), 100)
        self.assertEqual(aqi.pm25_aqi(55.4), 150)
        self.assertEqual(aqi.pm25_aqi(125.4), 200)
        self.assertEqual(aqi.pm10_aqi(54), 50)
        self.assertEqual(aqi.pm10_aqi(154), 100)
        self.assertEqual(aqi.pm10_aqi(254), 150)

    def test_truncation_matches_epa_worked_example(self):
        # EPA's own example: 35.9 ug/m3 PM2.5 -> AQI 102 (truncate to 35.9, not 36)
        self.assertEqual(aqi.pm25_aqi(35.9), 102)

    def test_overall_is_worst_pollutant(self):
        r = aqi.reading(10.0, 300)  # PM2.5 ~ 53, PM10 ~ 173
        self.assertEqual(r.dominant, "PM10")
        self.assertEqual(r.category, "Unhealthy")

    def test_missing_and_negative(self):
        self.assertIsNone(aqi.reading(None, None))
        self.assertEqual(aqi.reading(None, 20).dominant, "PM10")
        self.assertIsNone(aqi.pm25_aqi(-5))

    def test_above_scale_caps(self):
        self.assertEqual(aqi.pm25_aqi(9999), 500)

    def test_categories_and_advice_align(self):
        for threshold, name, _ in aqi.CATEGORIES:
            self.assertIn(name, aqi.ADVICE)


class Parsing(unittest.TestCase):
    def test_sample_parses(self):
        s = client.parse(SAMPLE)
        self.assertEqual(len(s.hours), 96)
        self.assertTrue(all(h.reading for h in s.hours))
        peaks = s.daily_peaks()
        self.assertEqual(len(peaks), 4)

    def test_current_picks_nearest_hour(self):
        s = client.parse(SAMPLE)
        cur = s.current(datetime(2026, 1, 15, 6, 20))
        self.assertEqual(cur.time.hour, 6)

    def test_handles_short_and_empty(self):
        self.assertEqual(client.parse({}).hours, [])
        partial = {"hourly": {"time": ["2026-01-15T00:00"], "pm2_5": [20]}}  # no pm10
        s = client.parse(partial)
        self.assertEqual(s.hours[0].reading.dominant, "PM2.5")


class Cli(unittest.TestCase):
    def run_cli(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = main(list(argv))
        return code, out.getvalue() + err.getvalue()

    def test_offline_city(self):
        code, text = self.run_cli("Almaty", "--offline")
        self.assertEqual(code, 0)
        self.assertIn("AQI", text)
        self.assertIn("Next days", text)

    def test_list(self):
        code, text = self.run_cli("--list")
        self.assertIn("Almaty", text)
        self.assertIn("Aktau", text)

    def test_unknown_city(self):
        code, text = self.run_cli("Gotham", "--offline")
        self.assertEqual(code, 2)
        self.assertIn("unknown city", text)

    def test_coords_and_json(self):
        code, text = self.run_cli("43.24", "76.89", "--offline", "--json")
        self.assertEqual(code, 0)
        data = json.loads(text)
        self.assertEqual(data["category"], "Moderate")


if __name__ == "__main__":
    unittest.main()
