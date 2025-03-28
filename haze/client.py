"""Fetches air-quality data from Open-Meteo (free, no API key) and parses it into
the shape the rest of the tool uses. Pure parsing is split out so it can be tested
against the bundled sample without any network.
"""
from __future__ import annotations

import json
import urllib.parse
import urllib.request
from dataclasses import dataclass
from datetime import datetime

from . import aqi

API = "https://air-quality-api.open-meteo.com/v1/air-quality"


@dataclass
class Hour:
    time: datetime
    pm25: float | None
    pm10: float | None
    reading: aqi.Reading | None


@dataclass
class Series:
    latitude: float
    longitude: float
    hours: list[Hour]

    def at(self, when: datetime) -> Hour | None:
        return min(self.hours, key=lambda h: abs((h.time - when).total_seconds()), default=None)

    def current(self, now: datetime | None = None) -> Hour | None:
        return self.at(now or datetime.now())

    def daily_peaks(self):
        """Worst AQI per calendar day, for the forecast strip."""
        by_day: dict[str, Hour] = {}
        for h in self.hours:
            if h.reading is None:
                continue
            key = h.time.date().isoformat()
            best = by_day.get(key)
            if best is None or h.reading.aqi > best.reading.aqi:
                by_day[key] = h
        return [by_day[k] for k in sorted(by_day)]


def parse(payload: dict) -> Series:
    hourly = payload.get("hourly") or {}
    times = hourly.get("time") or []
    pm25 = hourly.get("pm2_5") or []
    pm10 = hourly.get("pm10") or []
    hours = []
    for i, t in enumerate(times):
        a = pm25[i] if i < len(pm25) else None
        b = pm10[i] if i < len(pm10) else None
        hours.append(Hour(datetime.fromisoformat(t), a, b, aqi.reading(a, b)))
    return Series(payload.get("latitude", 0.0), payload.get("longitude", 0.0), hours)


def fetch(lat: float, lon: float, *, forecast_days: int = 3, past_days: int = 1, timeout: int = 20) -> Series:
    query = urllib.parse.urlencode({
        "latitude": lat, "longitude": lon,
        "hourly": "pm2_5,pm10", "forecast_days": forecast_days, "past_days": past_days,
    })
    with urllib.request.urlopen(f"{API}?{query}", timeout=timeout) as resp:
        return parse(json.load(resp))
