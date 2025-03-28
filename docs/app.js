import { parse, current, dailyPeaks, categorise, ADVICE } from "./aqi.js";

const $ = (id) => document.getElementById(id);
const API = "https://air-quality-api.open-meteo.com/v1/air-quality";
const GEO = "https://geocoding-api.open-meteo.com/v1/search";

const PRESETS = [
  ["Almaty", 43.24, 76.89], ["Astana", 51.13, 71.43], ["Shymkent", 42.32, 69.59],
  ["Aktau", 43.65, 51.16], ["Karaganda", 49.80, 73.10], ["Atyrau", 47.12, 51.88],
];

const store = {
  get() { try { return JSON.parse(localStorage.getItem("haze:last")); } catch { return null; } },
  set(v) { try { localStorage.setItem("haze:last", JSON.stringify(v)); } catch { /* private */ } },
};

// ---- data ----
let sampleCache = null;
async function sample() {
  if (!sampleCache) sampleCache = parse(await fetch("sample.json").then((r) => r.json()));
  return sampleCache;
}

async function load(lat, lon) {
  const url = `${API}?latitude=${lat}&longitude=${lon}&hourly=pm2_5,pm10&forecast_days=3&past_days=1&timezone=auto`;
  const resp = await fetch(url);
  if (!resp.ok) throw new Error(`Open-Meteo returned ${resp.status}`);
  return parse(await resp.json());
}

// ---- render ----
function paint(series, name, note) {
  const now = note ? new Date("2026-01-15T06:00:00") : new Date();
  const cur = current(series, now);
  if (!cur || !cur.reading) { $("status").textContent = "No readings for this location."; return; }
  const r = cur.reading;
  $("aqiNum").textContent = r.aqi;
  document.querySelector(".dial").style.borderColor = r.color;
  $("place").textContent = name;
  $("cat").textContent = r.category;
  $("cat").style.color = r.color;
  $("pm").textContent = `PM2.5 ${cur.pm25 ?? "–"} µg/m³   ·   PM10 ${cur.pm10 ?? "–"} µg/m³   ·   worst: ${r.dominant}`;
  $("advice").textContent = ADVICE[r.category];
  drawChart(series, now);
  drawForecast(series);
  document.title = `${r.aqi} ${r.category} · ${name} · haze`;
  $("status").textContent = note || "";
  $("status").className = "status" + (note ? " err" : "");
}

function drawChart(series, now) {
  // Window: 24h before "now" to end of today, PM2.5 line coloured by AQI band.
  const dayEnd = new Date(now); dayEnd.setHours(23, 59, 0, 0);
  const start = new Date(now.getTime() - 24 * 3600e3);
  const pts = series.hours.filter((h) => h.time >= start && h.time <= dayEnd && h.pm25 != null);
  const svg = $("chart");
  svg.innerHTML = "";
  if (pts.length < 2) return;
  const W = 720, H = 200, pad = 6;
  const maxAqi = Math.max(60, ...pts.map((p) => p.reading.aqi));
  const x = (i) => pad + (i / (pts.length - 1)) * (W - 2 * pad);
  const y = (aqi) => H - pad - (aqi / maxAqi) * (H - 2 * pad);
  // band backgrounds
  for (const [t, , color] of [[50, , "#3ec16a"], [100, , "#f5c518"], [150, , "#f5a524"], [200, , "#f04d4d"]].map(([a, , c]) => [a, 0, c])) {
    if (t > maxAqi) continue;
    const rect = document.createElementNS("http://www.w3.org/2000/svg", "line");
    rect.setAttribute("x1", pad); rect.setAttribute("x2", W - pad);
    rect.setAttribute("y1", y(t)); rect.setAttribute("y2", y(t));
    rect.setAttribute("stroke", color); rect.setAttribute("stroke-opacity", ".22"); rect.setAttribute("stroke-dasharray", "3 4");
    svg.append(rect);
  }
  // "now" marker
  const nowIdx = pts.findIndex((p) => p.time >= now);
  if (nowIdx > 0) {
    const mk = document.createElementNS("http://www.w3.org/2000/svg", "line");
    mk.setAttribute("x1", x(nowIdx)); mk.setAttribute("x2", x(nowIdx));
    mk.setAttribute("y1", pad); mk.setAttribute("y2", H - pad);
    mk.setAttribute("stroke", "#ffffff"); mk.setAttribute("stroke-opacity", ".25");
    svg.append(mk);
  }
  const d = pts.map((p, i) => `${i ? "L" : "M"}${x(i).toFixed(1)} ${y(p.reading.aqi).toFixed(1)}`).join(" ");
  const area = document.createElementNS("http://www.w3.org/2000/svg", "path");
  area.setAttribute("d", `${d} L${x(pts.length - 1)} ${H} L${x(0)} ${H} Z`);
  area.setAttribute("fill", "#f5c51818");
  svg.append(area);
  const line = document.createElementNS("http://www.w3.org/2000/svg", "path");
  line.setAttribute("d", d);
  line.setAttribute("fill", "none"); line.setAttribute("stroke", "#f5c518"); line.setAttribute("stroke-width", "2");
  svg.append(line);
  $("axis").innerHTML = `<span>${fmtHour(pts[0].time)}</span><span>now</span><span>${fmtHour(pts.at(-1).time)}</span>`;
}

function drawForecast(series) {
  const peaks = dailyPeaks(series);
  $("forecast").innerHTML = "";
  for (const h of peaks) {
    const r = h.reading;
    const el = document.createElement("div");
    el.className = "day";
    el.style.borderTopColor = r.color;
    el.innerHTML = `<div class="d">${h.time.toLocaleDateString(undefined, { weekday: "short", day: "numeric" })}</div>
      <div class="v" style="color:${r.color}">${r.aqi}</div><div class="c">${r.category}</div>`;
    $("forecast").append(el);
  }
}

const fmtHour = (d) => d.toLocaleTimeString(undefined, { hour: "2-digit", minute: "2-digit" });

// ---- selection ----
async function select(name, lat, lon) {
  store.set({ name, lat, lon });
  for (const b of $("chips").children) b.classList.toggle("on", b.dataset.name === name);
  $("status").textContent = "Loading live data…";
  try {
    paint(await load(lat, lon), name, "");
  } catch (e) {
    const s = await sample();
    paint(s, name + " (sample)", `Couldn't reach Open-Meteo (${e.message}). Showing bundled sample data.`);
  }
}

function buildChips() {
  $("chips").innerHTML = "";
  for (const [name, lat, lon] of PRESETS) {
    const b = document.createElement("button");
    b.textContent = name; b.dataset.name = name;
    b.addEventListener("click", () => select(name, lat, lon));
    $("chips").append(b);
  }
}

// ---- search (Open-Meteo geocoder) ----
let searchTimer;
$("q").addEventListener("input", () => {
  clearTimeout(searchTimer);
  const text = $("q").value.trim();
  if (text.length < 2) { $("suggest").hidden = true; return; }
  searchTimer = setTimeout(async () => {
    try {
      const r = await fetch(`${GEO}?name=${encodeURIComponent(text)}&count=6`).then((x) => x.json());
      const list = r.results || [];
      $("suggest").innerHTML = "";
      for (const c of list) {
        const li = document.createElement("li");
        li.innerHTML = `${c.name} <small>${[c.admin1, c.country].filter(Boolean).join(", ")}</small>`;
        li.addEventListener("click", () => {
          $("q").value = ""; $("suggest").hidden = true;
          select(c.name, c.latitude, c.longitude);
        });
        $("suggest").append(li);
      }
      $("suggest").hidden = !list.length;
    } catch { $("suggest").hidden = true; }
  }, 250);
});
document.addEventListener("click", (e) => { if (!e.target.closest("form")) $("suggest").hidden = true; });
$("search").addEventListener("submit", (e) => e.preventDefault());

// ---- start ----
buildChips();
const last = store.get();
if (last) select(last.name, last.lat, last.lon);
else select(...PRESETS[0]);
