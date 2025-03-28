import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { pm25Aqi, pm10Aqi, reading, parse, current, dailyPeaks } from "../docs/aqi.js";

const ROOT = fileURLToPath(new URL("..", import.meta.url));
const SAMPLE = JSON.parse(readFileSync(ROOT + "docs/sample.json", "utf8"));

test("matches EPA breakpoints", () => {
  assert.equal(pm25Aqi(9.0), 50);
  assert.equal(pm25Aqi(35.4), 100);
  assert.equal(pm25Aqi(35.9), 102);
  assert.equal(pm10Aqi(154), 100);
  assert.equal(pm25Aqi(-5), null);
  assert.equal(pm25Aqi(9999), 500);
});

test("overall AQI is the worst pollutant", () => {
  const r = reading(10.0, 300);
  assert.equal(r.dominant, "PM10");
  assert.equal(r.category, "Unhealthy");
  assert.equal(reading(null, null), null);
});

test("parses the bundled sample like Python", () => {
  const s = parse(SAMPLE);
  assert.equal(s.hours.length, 96);
  assert.ok(s.hours.every((h) => h.reading));
  assert.equal(dailyPeaks(s).length, 4);
});

// Parity check: the JS reading must equal the Python reading for every hour of the sample.
test("JS AQI equals Python AQI across the whole sample", () => {
  const py = JSON.parse(readFileSync(ROOT + "tests/py_readings.json", "utf8"));
  const s = parse(SAMPLE);
  s.hours.forEach((h, i) => {
    assert.equal(h.reading.aqi, py[i].aqi, `hour ${i}`);
    assert.equal(h.reading.category, py[i].category, `hour ${i}`);
  });
});
