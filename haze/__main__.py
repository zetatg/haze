"""haze CLI.

  haze Almaty                 current air quality + 3-day outlook
  haze Aktau --hours          hour-by-hour for today
  haze 43.24 76.89            raw coordinates
  haze --list                 preset cities

Live data from Open-Meteo (no API key). Pass --offline to use the bundled sample.
"""
import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

from . import __version__, aqi, client
from .cities import CITIES, resolve

SAMPLE = Path(__file__).resolve().parent.parent / "docs" / "sample.json"


def bar(aqi_value: int, width: int = 28) -> str:
    filled = min(width, round(aqi_value / 300 * width))
    return "[" + "#" * filled + "-" * (width - filled) + "]"


def line(label, hour, out):
    r = hour.reading
    if r is None:
        out.write(f"{label}: no data\n")
        return
    out.write(f"{label}  AQI {r.aqi:>3}  {bar(r.aqi)}  {r.category}\n")


def show(series, name, args, out):
    now = datetime(2026, 1, 15, 6, 0) if args.offline else datetime.now()
    cur = series.current(now)
    if cur is None or cur.reading is None:
        out.write("haze: no readings available for that location\n")
        return 1
    r = cur.reading
    out.write(f"\n{name}  ({series.latitude:.2f}, {series.longitude:.2f})\n")
    out.write(f"  AQI {r.aqi}  -  {r.category}  (driven by {r.dominant})\n")
    out.write(f"  {bar(r.aqi)}\n")
    out.write(f"  PM2.5 {cur.pm25} ug/m3   PM10 {cur.pm10} ug/m3\n")
    out.write(f"  {aqi.ADVICE[r.category]}\n")
    if args.hours:
        out.write("\n  Today, hour by hour:\n")
        today = cur.time.date()
        for h in series.hours:
            if h.time.date() == today and h.time.hour % 3 == 0:
                line(f"  {h.time:%H:%M}", h, out)
    else:
        out.write("\n  Next days (worst of each day):\n")
        for h in series.daily_peaks():
            line(f"  {h.time:%a %d}", h, out)
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(prog="haze", description="Air quality for a city, from Open-Meteo (no API key).")
    ap.add_argument("where", nargs="*", help="city name, or latitude longitude")
    ap.add_argument("--hours", action="store_true", help="show today hour by hour")
    ap.add_argument("--offline", action="store_true", help="use the bundled sample instead of the live API")
    ap.add_argument("--list", action="store_true", help="list preset cities")
    ap.add_argument("--json", action="store_true", help="print the current reading as JSON")
    ap.add_argument("--version", action="version", version=__version__)
    args = ap.parse_args(argv)

    if args.list:
        for key, (lat, lon, label) in CITIES.items():
            print(f"  {label:<12} {lat:>6.2f}, {lon:>6.2f}")
        return 0

    where = args.where or ["Almaty"]
    name = None
    try:
        if len(where) == 2 and _isnum(where[0]) and _isnum(where[1]):
            lat, lon = float(where[0]), float(where[1])
            name = f"{lat:.2f}, {lon:.2f}"
        else:
            hit = resolve(" ".join(where))
            if not hit:
                print(f"haze: unknown city '{' '.join(where)}'. Try --list, or give coordinates.", file=sys.stderr)
                return 2
            lat, lon, name = hit

        if args.offline:
            series = client.parse(json.loads(SAMPLE.read_text()))
            name = name + " (sample)"
        else:
            series = client.fetch(lat, lon)
    except OSError as e:
        print(f"haze: couldn't reach Open-Meteo ({e}). Try --offline for the bundled sample.", file=sys.stderr)
        return 1

    if args.json:
        now = datetime(2026, 1, 15, 6, 0) if args.offline else datetime.now()
        cur = series.current(now)
        r = cur.reading if cur else None
        print(json.dumps({"city": name, "aqi": r.aqi if r else None,
                          "category": r.category if r else None,
                          "pm2_5": cur.pm25 if cur else None, "pm10": cur.pm10 if cur else None}))
        return 0
    return show(series, name, args, sys.stdout)


def _isnum(s):
    try:
        float(s)
        return True
    except ValueError:
        return False


if __name__ == "__main__":
    sys.exit(main())
