// US EPA AQI, matching haze/aqi.py. tests/ checks the two agree.
export const PM25 = [[0.0,9.0,0,50],[9.1,35.4,51,100],[35.5,55.4,101,150],[55.5,125.4,151,200],[125.5,225.4,201,300],[225.5,500.4,301,500]];
export const PM10 = [[0,54,0,50],[55,154,51,100],[155,254,101,150],[255,354,151,200],[355,424,201,300],[425,604,301,500]];
export const CATEGORIES = [[50,"Good","#3ec16a"],[100,"Moderate","#f5c518"],[150,"Unhealthy for sensitive groups","#f5a524"],[200,"Unhealthy","#f04d4d"],[300,"Very unhealthy","#a34bd3"],[10000,"Hazardous","#8b2e3c"]];
export const ADVICE = {
  "Good":"Air quality is fine. Enjoy being outside.",
  "Moderate":"Fine for most. Unusually sensitive people might cut back on long, hard exertion outdoors.",
  "Unhealthy for sensitive groups":"People with heart or lung conditions, children and older adults should limit prolonged exertion outdoors.",
  "Unhealthy":"Everyone may start to feel effects. Sensitive groups should avoid being outside for long.",
  "Very unhealthy":"Health alert. Avoid outdoor exertion; keep windows closed if you can.",
  "Hazardous":"Emergency conditions. Stay indoors with filtered air if possible.",
};

const truncate = (v, d) => { const f = 10 ** d; return Math.trunc(v * f) / f; };

function subIndex(c, table, decimals) {
  if (c == null || c < 0) return null;
  c = truncate(c, decimals);
  for (const [cLo, cHi, iLo, iHi] of table) {
    if (c <= cHi) { c = Math.max(c, cLo); return Math.round((iHi - iLo) / (cHi - cLo) * (c - cLo) + iLo); }
  }
  return table[table.length - 1][3];
}

export const pm25Aqi = (c) => subIndex(c, PM25, 1);
export const pm10Aqi = (c) => subIndex(c, PM10, 0);

export function categorise(aqi) {
  for (const [t, name, color] of CATEGORIES) if (aqi <= t) return [name, color];
  return [CATEGORIES.at(-1)[1], CATEGORIES.at(-1)[2]];
}

export function reading(pm25, pm10) {
  const parts = [["PM2.5", pm25Aqi(pm25)], ["PM10", pm10Aqi(pm10)]].filter(([, v]) => v != null);
  if (!parts.length) return null;
  const [dominant, aqi] = parts.reduce((a, b) => (b[1] > a[1] ? b : a));
  const [category, color] = categorise(aqi);
  return { aqi, category, color, dominant };
}

// Parse Open-Meteo's air-quality JSON into hourly rows with readings.
export function parse(payload) {
  const h = payload.hourly || {};
  const times = h.time || [], pm25 = h.pm2_5 || [], pm10 = h.pm10 || [];
  const hours = times.map((t, i) => {
    const a = pm25[i] ?? null, b = pm10[i] ?? null;
    return { time: new Date(t + (t.length <= 16 ? ":00" : "")), iso: t, pm25: a, pm10: b, reading: reading(a, b) };
  });
  return { latitude: payload.latitude ?? 0, longitude: payload.longitude ?? 0, hours };
}

export function current(series, now = new Date()) {
  let best = null, bestGap = Infinity;
  for (const h of series.hours) {
    const gap = Math.abs(h.time - now);
    if (gap < bestGap) { bestGap = gap; best = h; }
  }
  return best;
}

export function dailyPeaks(series) {
  const byDay = new Map();
  for (const h of series.hours) {
    if (!h.reading) continue;
    const key = h.iso.slice(0, 10);  // group by the API's own date, not a TZ-shifted one
    const cur = byDay.get(key);
    if (!cur || h.reading.aqi > cur.reading.aqi) byDay.set(key, h);
  }
  return [...byDay.keys()].sort().map((k) => byDay.get(k));
}
