"""US EPA Air Quality Index from pollutant concentrations.

The AQI is a piecewise-linear scale: each pollutant has a table of
concentration breakpoints mapped to index breakpoints, and the overall AQI is
the worst (highest) across pollutants. PM2.5 breakpoints follow the EPA's 2024
revision (the Good/Moderate boundary at 9.0 ug/m3).
"""
from __future__ import annotations

from dataclasses import dataclass

# (C_low, C_high, I_low, I_high) per pollutant. Concentrations in ug/m3, 24h average.
PM25 = [
    (0.0, 9.0, 0, 50), (9.1, 35.4, 51, 100), (35.5, 55.4, 101, 150),
    (55.5, 125.4, 151, 200), (125.5, 225.4, 201, 300), (225.5, 500.4, 301, 500),
]
PM10 = [
    (0, 54, 0, 50), (55, 154, 51, 100), (155, 254, 101, 150),
    (255, 354, 151, 200), (355, 424, 201, 300), (425, 604, 301, 500),
]

CATEGORIES = [
    (50, "Good", "#3ec16a"),
    (100, "Moderate", "#f5c518"),
    (150, "Unhealthy for sensitive groups", "#f5a524"),
    (200, "Unhealthy", "#f04d4d"),
    (300, "Very unhealthy", "#a34bd3"),
    (10_000, "Hazardous", "#8b2e3c"),
]

ADVICE = {
    "Good": "Air quality is fine. Enjoy being outside.",
    "Moderate": "Fine for most. Unusually sensitive people might cut back on long, hard exertion outdoors.",
    "Unhealthy for sensitive groups": "People with heart or lung conditions, children and older adults should limit prolonged exertion outdoors.",
    "Unhealthy": "Everyone may start to feel effects. Sensitive groups should avoid being outside for long.",
    "Very unhealthy": "Health alert. Avoid outdoor exertion; keep windows closed if you can.",
    "Hazardous": "Emergency conditions. Stay indoors with filtered air if possible.",
}


@dataclass(frozen=True)
class Reading:
    aqi: int
    category: str
    color: str
    dominant: str  # which pollutant set the AQI


def _truncate(value: float, decimals: int) -> float:
    f = 10 ** decimals
    return int(value * f) / f


def _sub_index(concentration: float, table, decimals: int) -> int | None:
    if concentration is None or concentration < 0:
        return None
    c = _truncate(concentration, decimals)
    for c_lo, c_hi, i_lo, i_hi in table:
        if c <= c_hi:
            c = max(c, c_lo)
            return round((i_hi - i_lo) / (c_hi - c_lo) * (c - c_lo) + i_lo)
    return table[-1][3]  # above the top of the scale: cap at the maximum


def pm25_aqi(concentration: float) -> int | None:
    return _sub_index(concentration, PM25, 1)


def pm10_aqi(concentration: float) -> int | None:
    return _sub_index(concentration, PM10, 0)


def categorise(aqi: int) -> tuple[str, str]:
    for threshold, name, color in CATEGORIES:
        if aqi <= threshold:
            return name, color
    return CATEGORIES[-1][1], CATEGORIES[-1][2]


def reading(pm25: float | None, pm10: float | None) -> Reading | None:
    """Overall AQI from PM2.5 and PM10 (the two Open-Meteo gives for free)."""
    parts = [("PM2.5", pm25_aqi(pm25)), ("PM10", pm10_aqi(pm10))]
    parts = [(name, value) for name, value in parts if value is not None]
    if not parts:
        return None
    dominant, aqi = max(parts, key=lambda p: p[1])
    name, color = categorise(aqi)
    return Reading(aqi, name, color, dominant)
