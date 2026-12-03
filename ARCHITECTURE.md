# Teeolud – architecture and data connections

Teeolud is a single-page web app (`index.html`, one file) hosted on GitHub Pages. It plans a route from the phone's GPS position to a typed destination, matches Tarktee.ee road-weather stations, electronic signs and warnings to that route, and shows them in a minimal driving screen.

There is no backend. All requests go straight from the phone's browser to the services below. Nothing is sent anywhere except the route request (start and destination coordinates) to HeiGIT.

_Last updated: 3 Dec 2026_

```mermaid
flowchart LR
  subgraph Host["Hosting and libraries"]
    GH["GitHub Pages<br/>index.html"]
    UNPKG["unpkg<br/>Leaflet 1.9.4"]
    CARTO["CARTO<br/>map tiles"]
    GF["Google Fonts<br/>Nunito"]
  end
  subgraph Phone["Teeolud on the phone"]
    PLAN["Planning"]
    MATCH["Route matching"]
    DRIVE["Driving mode"]
    LOOP["Refresh loop"]
    OFF["Off-route → new route"]
    LOG["Drive log"]
    API["Phone APIs<br/>GPS, Wake Lock, localStorage, clipboard"]
  end
  subgraph HeiGIT["HeiGIT (OpenRouteService)"]
    PEL["Pelias geocoding"]
    ORS["Directions driving-car"]
  end
  subgraph Tarktee["Tarktee.ee ArcGIS REST (tram = live)"]
    WS["road_weather_stations"]
    CAM["road_cameras"]
    VMS["vms_traffic_signs"]
    WAZE["waze"]
    OPS["operative_info<br/>0 reports · 1 accidents"]
  end
  GH --> Phone
  UNPKG --> Phone
  CARTO --> Phone
  GF --> Phone
  PEL --> PLAN
  ORS --> PLAN
  ORS --> OFF
  WS --> MATCH
  CAM --> MATCH
  VMS --> MATCH
  WAZE --> MATCH
  OPS --> MATCH
  MATCH --> DRIVE
  LOOP --> MATCH
  API --> DRIVE
  DRIVE --> LOG
```

---

## 1. Hosting and libraries

| What | URL | Notes |
|---|---|---|
| App | GitHub Pages, file `index.html` | Single self-contained file. The app icon is embedded as base64. |
| Map library | `https://unpkg.com/leaflet@1.9.4/dist/leaflet.js` and `.css` | Used only on the planning screen. |
| Map tiles | `https://{s}.basemaps.cartocdn.com/light_all/{z}/{x}/{y}{r}.png?key=<CARTO_KEY>` | Needs a CARTO key. Key is the constant `CARTO_KEY` in `index.html`. |
| Font | `https://fonts.googleapis.com/css2?family=Nunito:wght@400;600;700;800&display=swap` | Whole app uses Nunito. |

## 2. Routing – HeiGIT (OpenRouteService)

`api.openrouteservice.org` was retired. The service now lives at `api.heigit.org`. Key is the constant `ORS_KEY` in `index.html`. It is managed in the OpenRouteService / HeiGIT account dashboard.

| Call | Request | Used for |
|---|---|---|
| Geocoding | `GET https://api.heigit.org/pelias/v1/search?api_key=<ORS_KEY>&text=<destination>&boundary.country=EE&size=1` | Destination text → `[lng, lat]` (first result, Estonia only). |
| Directions | `POST https://api.heigit.org/openrouteservice/v2/directions/driving-car/geojson`<br/>Header `Authorization: <ORS_KEY>`, `Content-Type: application/json`<br/>Body `{"coordinates": [[lngStart, latStart], [lngDest, latDest]]}` | Route line (GeoJSON LineString) plus `summary.distance` (m) and `summary.duration` (s). Called at planning and again for a new route when off-route. |

The start point is always the phone's GPS position. There is no start field.

## 3. Tarktee.ee live data (ArcGIS REST)

**Base:** `https://tarktee.ee/tarktee/rest/services/`

**Live data is in the `tram` folder.** The root-folder copies with the same names are frozen: `road_weather_stations` since March 2026, `waze` and `vms_traffic_signs` since June 2026. The app tries `tram/…` first and falls back to the root copy only if the live one fails. The log shows the source as `tram` (live) or `vana` (old copy).

**Query used for every layer:**

```
/MapServer/<layer>/query?where=1%3D1&outFields=*&outSR=3301&f=json&resultRecordCount=1000
```

- **Coordinates:** EPSG:3301 (Estonian L-EST97). The server ignores `outSR=4326`. The app converts with `lcc3301ToWgs84()`.
- **Timestamps:** epoch milliseconds.
- **CORS:** open, so the browser can call it directly. No key is needed.

### 3.1 Road weather stations – `tram/road_weather_stations`, layer 0

| Field | Meaning in the app |
|---|---|
| `site_name` | Station name |
| `measurement_time` | Reading time. Older than 45 min → "andmed puuduvad" (driving). Older than 1 h → marked outdated (planning list). |
| `road_temp`, `air_temp` | °C |
| `road_status` | DRY → kuiv, MOIST → niiske, WET → märg, MOIST_AND_CHEMICAL → soolaniiske, WET_AND_CHEMICAL → soolamärg |
| `precipitation_type`, `precipitation_intensity` | e.g. NO_PRECIPITATION, SNOW, RAIN. Words: Lumi, Lörts, Vihm, Jäävihm, Rahe, Uduvihm, Sademed. |

**Matching:** a station counts if it is within **300 m** of the route line.

### 3.2 Road cameras – `tram/road_cameras`, layer 0

Many camera sites carry weather readings, e.g. Tõrenurme. The fields are the same as the weather stations, except that `weather_time` holds the reading time (mapped to `measurement_time`). The app also uses `closest_weather_station` and `distance` to skip cameras that duplicate a real station.

### 3.3 Electronic signs – `tram/vms_traffic_signs`, layer 0

About 180 signs, on roads 1, 2, 4 and 11 only.

| Field | Meaning in the app |
|---|---|
| `road_nr`, `road_name`, `road_km` | Location (shown in the log) |
| `angle` | **Driving direction the sign serves**, in degrees. Verified 30 Nov 2026 at road 4 km 124.7: angle 184 is the southbound sign (50 km/h), angle 2 is the northbound one (70 km/h). |
| `speed_limit` | km/h, or null |
| `warning` | slipperyRoad → Libe tee, animalsOnRoad → Loomad teel, otherDangers → Muu oht, roadworks → Teetööd, snow → Lumi, queue → Ummik |
| `data_retrieved_at` | Older than 1 h → sign ignored |
| `last_import_successful` | Must be 1, otherwise the sign is ignored |

Rules:

- **Matching:** a sign must be within 60 m of the route line, and its angle within ±60° of the route bearing at that point.
- **One gantry = several records** at the same spot (speed panel, warning panel). Records within 40 m are merged: speed from one, warning from another.
- **Current sign:** the last sign passed, shown for up to 20 km.
- **No free text:** the layer has no free-text field. The wording on the physical sign is not available. Signs saying e.g. "object on road" most likely arrive as `otherDangers`.

### 3.4 Waze – `tram/waze`, layer 0

| Field | Meaning in the app |
|---|---|
| `alert_type` | HAZARD_ON_ROAD_POT_HOLE → Auk teel, HAZARD_ON_ROAD_OBJECT → Ese teel (others mapped generically) |
| `published_at`, `waze_id` | All reports are shown, with no age limit |

**Matching:** within 50 m of the route line. Tarktee passes on only hazard types; as of Dec 2026 that is about 120 potholes and 1 object nationwide. There are no police, jam or accident alerts.

### 3.5 Operative info – `tram/operative_info`

| Layer | Content | Fields used | Shown as |
|---|---|---|---|
| 0 `restrictions_hosis_points` | Road-user reports | `worktype_code` (e.g. T1007_ROADKILL_SMALL), `priority`, `source` | Hukkunud loom, Ese teel, Puu teel, Auk teel, Libe tee, Vesi teel, else "Teade teel" |
| 1 `accidents` | Accidents | `importance` (L/M/H), `created_at`, `road_nr` | Õnnetus (red if H, amber otherwise) |

**Matching:** within 80 m of the route line.

### 3.6 Other Tarktee services, not used yet

These are available in `tram/` if needed later:

- `detours` (has free-text `description`)
- `restrictions_*`
- `ice_roads`
- `speed_cameras`
- `traffic_detectors`
- `road_surfaces`
- `emergency_events`
- `kilometer_points`

## 4. Phone APIs

| API | Use |
|---|---|
| Geolocation | `watchPosition` (continuous, high accuracy) plus `getCurrentPosition` backup every 60 s and on the refresh button |
| Screen Wake Lock | Keeps the screen on while driving |
| localStorage | `teeolud-log` (drive log, max 500 entries), `teeolud-theme` (dark/light). The Home Screen app has its own storage, separate from Safari. |
| Clipboard | "Kopeeri logi" (with a textarea fallback) |
| speechSynthesis | Present but **off** (`DRIVE.VOICE = false`). The iPhone has no Estonian voice. |

iOS notes:

- **Safari bars:** iOS 26 Safari tints its bars from the page background, so the driving screen sets the html and body background (black in dark mode).
- **Full screen:** for a true full screen, use the Home Screen app (`apple-mobile-web-app-capable`).
- **Background:** the page pauses in the background or when the screen is locked. A web app cannot avoid this.

## 5. Timings and thresholds

All of these are in the `DRIVE` and `WARN` constants near the top of the driving-mode code.

| Setting | Value |
|---|---|
| Data refresh | every 5 min, plus the refresh button |
| Download older than | 30 min → grey "Andmed vananenud" |
| Station reading older than | 45 min → "andmed puuduvad" |
| GPS lost | no fix for 2 min → grey state |
| Look-ahead for warnings | 30 km |
| Station passed | 50 m behind your furthest point (never comes back) |
| Off-route | more than 150 m from the route for 20 s → new route (max once per minute) |
| Ice rule | road ≤ 0 °C and wet/moist, or frozen precipitation → JÄITEOHT |
| Caution rule | road 0…+2 °C and wet/moist, or ≤ 0 °C with salt, or any precipitation → ETTEVAATUST |

## 6. Driving screen (top to bottom)

1. **Top row:**
   - **Left:** the next station in road order. Full colour if ice or caution, grey if no data.
   - **Right:** the current sign (speed circle, warning, "tabloo praegu").
2. **One line:** the nearest warning ahead (sign warning, Waze, accident or report) with km.
3. **Two one-line rows:** the following two stations (icon · km · name · surface · temperature).
4. **Bar:** theme · data age · GPS · refresh · Lõpeta.
5. **Log:** one line high, swipe to scroll.

## 7. Drive log lines

| Tag | Meaning |
|---|---|
| `START` / `STOPP` | Drive start (route, stations) / end (km, stations passed) |
| `ANDMED` | Data refresh: source, station count, newest reading, `tablood N (teine suund M) · waze N · õnnetused N · teated N` |
| `GPS` | Position, accuracy, speed, `teest N m` (distance from route). Every 30 s or 500 m. |
| `MÖÖDA` | Station passed |
| `TABLOO` / `EES` | Current sign changed / warnings ahead changed |
| `TEE` | Off route, back on route, new route |
| `OLEK` / `EKRAAN` | Station status change / top card or grey state change |
| `VIGA` | Error |

## 8. Keys

| Key | Constant in `index.html` | Where to renew |
|---|---|---|
| OpenRouteService / HeiGIT | `ORS_KEY` | OpenRouteService account dashboard |
| CARTO basemaps | `CARTO_KEY` | CARTO account |

Both keys are visible in the page source (no backend). That is acceptable for personal use, but rotate them if the link spreads.

## 9. Testing before release

Every change runs an automatic test (Playwright, headless Chromium) with mocked services:

- **Checks:** JavaScript errors, text overflow and clipping in every driving card, and behaviour (passed stations, merged signs, off-route re-route, Lõpeta, denied location).
- **Reference screens:** a fixed set with sample data. Six states (hazard, <1 km, data missing, last station, waiting for GPS, GPS lost), at 375 and 320 px, in dark and light mode.

Visual changes are shown as before/after screens and approved before the file is built.

The tests are in `tests/`. See `tests/README.md` (run with `bash tests/run.sh tests/baseline`).
