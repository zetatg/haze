# haze

Check the air quality for any city — current US AQI, the pollutants behind it, the last
24 hours, and a 3-day outlook. Live data from [Open-Meteo](https://open-meteo.com/), which
is free and needs **no API key**.

**Live page:** https://zetatg.github.io/haze/

![haze dashboard showing Almaty at AQI 88 with a 24-hour chart and 3-day forecast](docs/screenshot.png)

## Command line

Python 3.9+, no dependencies.

```
$ python -m haze Almaty
Almaty  (43.24, 76.89)
  AQI 88  -  Moderate  (driven by PM2.5)
  [########--------------------]
  PM2.5 29.2 µg/m³   PM10 52.5 µg/m³
  Fine for most. Unusually sensitive people might cut back on long, hard exertion outdoors.

  Next days (worst of each day):
  Thu 15  AQI 176  [################------------]  Unhealthy
  ...
```

| | |
|---|---|
| `haze Almaty` | current air quality + 3-day outlook |
| `haze Aktau --hours` | today, hour by hour |
| `haze 43.24 76.89` | raw coordinates |
| `haze --list` | preset Kazakh cities |
| `haze Almaty --json` | machine-readable output |
| `haze Almaty --offline` | use the bundled sample instead of the live API |

## How the AQI is computed

The US EPA AQI is a piecewise-linear scale. Each pollutant (here PM2.5 and PM10) has a
table of concentration breakpoints mapped to index breakpoints; the overall AQI is the
worst across pollutants. PM2.5 uses the EPA's 2024 revision (the Good/Moderate boundary at
9.0 µg/m³). The maths lives in one place (`haze/aqi.py` and `docs/aqi.js`) and a test checks
the Python and JavaScript versions agree hour-for-hour across the sample data.

## Code

```
haze/aqi.py      the EPA AQI maths (shared source of truth)
haze/client.py   fetch from Open-Meteo + parse (parsing is testable without network)
haze/cities.py   preset Kazakh cities
haze/__main__.py the CLI
docs/            the dashboard (vanilla JS, hand-drawn SVG chart, no chart library)
docs/sample.json a bundled real-shaped sample, used as an offline fallback and test fixture
tests/           Python + Node tests, including JS↔Python AQI parity
```

The web page fetches live data and falls back to the bundled sample if the network is
unavailable, so it never shows a blank screen.

```
python -m unittest discover -s tests -v
node --test "tests/*.test.mjs"
```

## Origin

This began as an air-quality data analysis idea in spring 2025, and grew into this standalone dashboard and CLI.

## License

MIT
