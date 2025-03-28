"""A few preset cities so the tools work without a geocoding call. The web page can
also search any city via Open-Meteo's geocoder."""
CITIES = {
    "almaty": (43.24, 76.89, "Almaty"),
    "astana": (51.13, 71.43, "Astana"),
    "shymkent": (42.32, 69.59, "Shymkent"),
    "aktau": (43.65, 51.16, "Aktau"),
    "karaganda": (49.80, 73.10, "Karaganda"),
    "atyrau": (47.12, 51.88, "Atyrau"),
    "oskemen": (49.95, 82.61, "Oskemen"),
    "pavlodar": (52.29, 76.97, "Pavlodar"),
}


def resolve(name: str):
    key = name.strip().lower()
    if key in CITIES:
        return CITIES[key]
    for k, v in CITIES.items():
        if k.startswith(key):
            return v
    return None
