# CLAUDE.md – notes for Claude working on Teeolud

Read this first, then `ARCHITECTURE.md` (data connections) and `tests/README.md` (tests).
Last updated: 3 Dec 2026.

## What this is

Teeolud is Sander's personal road-weather app for driving in Estonia. It is one file, `index.html`, served by GitHub Pages and used on an iPhone, usually as a Home Screen app.

- **Planning:** type a destination. The start point is always GPS.
- **Driving mode:** shows the next Tarktee weather stations, the current electronic sign, and the next warning along the route.
- The UI language is **Estonian**. Code comments are English.

## How Sander wants us to work

These were agreed explicitly. Follow them.

1. **Plan first, then ask permission to build.** Use pop-up multiple-choice questions (he is usually on his phone). Be concise.
2. **Visual changes:**
   - Build in a draft.
   - Run the tests.
   - Send **before/after screens with sample data** (`tests/out/sheet-before-after.png`).
   - Wait for his OK, and only then hand over the file.
   - Bug fixes that change nothing visible can go straight to the file, after the tests pass.
3. **Run `bash tests/run.sh tests/baseline` on every change.** Never deliver on `RESULT: FAIL`. After an approved visual change, refresh `tests/baseline/`.
4. **Smallest change.** Don't add things he didn't ask for. Propose improvements separately.
5. **Deliver as `teeolud.html`**, with the note "Rename to index.html when you upload it to GitHub Pages". He uploads by hand.
6. **Validate with his drive logs.** He pastes the "Kopeeri logi" output. Check it against live Tarktee data before concluding anything. Several "bugs" turned out to be source gaps or him driving off the planned route.
7. **Mind the version.** If a log lacks newer fields (e.g. `teest N m` on GPS lines), he is still running an older upload.

## Hard-won facts (don't rediscover these)

**Tarktee data**
- **Live data is in `…/rest/services/tram/…`.** The root copies are frozen. "tram" is only Tarktee's folder name, not tram/streetcar data; Sander asked about this once. Declined renaming it in the log.
- **The shell can't reach tarktee.ee** (sandbox proxy). Query it from the browser: the built-in browser on the tarktee.ee origin with `fetch()` works.
- **Coordinates are EPSG:3301** whatever `outSR` you ask for. Use `lcc3301ToWgs84()` in the app, `to3301()` in the tests.
- **VMS `angle` = driving direction the sign serves** (offset 0). Verified with Sander on Tarktee: road 4 km 124.7, southbound sees 50, northbound 70.
- **One gantry = several VMS records** at the same spot; merge within 40 m. The layer has **no free text**: only codes slipperyRoad, animalsOnRoad, otherDangers, roadworks, snow, queue.
- **The Waze layer** holds only hazards (about 120 potholes, a few objects). "waze 0" on a route is normal.
- **Tarktee readings are often 20–30 min old** on arrival. The station limit is therefore 45 min (was 30, which caused grey flicker).

**Routing**
- **OpenRouteService** moved to `api.heigit.org` (Pelias + directions). The old api.openrouteservice.org is retired.

**iPhone and Safari**
- **No Estonian TTS voice**, so voice alerts are **off** (`DRIVE.VOICE=false`). Sander asked to remove them, so don't re-enable them unasked.
- **The page pauses in the background or when locked.** Nothing to fix; it's a web-app limit.
- **iOS 26 Safari tints its bars from the html/body background**, not from theme-color. In Safari the driving screen ends at 100svh, above the floating toolbar. In the Home Screen app (`display-mode: standalone`) it fills the screen, and the planning page underneath is hidden while driving, otherwise a white strip shows.
- **The Claude preview pane blocks external requests.** Test in the Playwright harness or on the phone, not in the preview.

## Design decisions (driving screen)

Agreed with Sander step by step. Change them only on request.

- **Dark by default and black background**, with a theme toggle.
- **Font:** Nunito everywhere.
- **No scrolling or animation**, except the log, which is one line high and swipeable.
- **Top row, left:** the next station in **road order**, not the nearest hazard. He found it confusing when it showed a station further ahead. Full colour only if ICE/CAUTION/NONE.
- **Top row, right:** the current sign. Speed circle, warning, "tabloo praegu", or "tablood puuduvad".
- **One warning line**, the nearest ahead within 30 km: sign warnings, Waze, accidents, road-user reports. It had two lines; he asked to remove the second.
- **Two one-line station rows** (icon · km · name · surface · temp). "N h vana" when data is old.
- **Bar:** theme · "Andmed N min" (just "N min" on narrow screens) · GPS · refresh · Lõpeta.
- **Never:**
  - the word "KORRAS" on cards
  - minutes/ETA in the top card
  - browser notices in the footer
  - voice for signs
- **Passed stations never return.** Driving order uses `maxAlong`.
- **Leaving the route** (150 m for 20 s) → a new route from GPS to the same destination.

## Code map (index.html)

- **CSS:** `#drive` is the driving screen grid. `.d-band` covers stations (`.b-row` is the one-line rows), `.d-sign` the sign card, `.d-line` the warning line.
- **Constants:**
  - `DRIVE` (timings, thresholds)
  - `WARN` (sign and Waze matching)
  - `VMS_WORD`, `WAZE_WORD`, `reportWord()` (Estonian labels)
  - `SURFACE_WORDS`
- **Data:**
  - `fetchLayer()` (tram first, then old copy)
  - `fetchWeatherStations()`, `fetchCameraStations()`, `fetchRoadWarnings()`
  - `buildMatched()`, `matchWarnings()` (signs merge, direction filter, events)
- **Driving:**
  - `startDriving()`, `stopDriving()`, `onFix()` (off-route check), `reroute()`
  - `evaluate()` (top + rows + log), `renderBand()`, `renderWarnings()`
- **Log:** `log(kind, text)`; tags are listed in ARCHITECTURE.md §7. Shown by `renderLog()`, copied by `logText()`.
- **Test hook:** `window.teeolud = {drive, evaluate, DRIVE, logText, stations}`. The tests depend on it, so keep it.
- **Editing:** edit `index.html` directly. Earlier sessions used a template with an `@@ICON@@` placeholder; the built file already contains the icon.

## Open ideas, not requested yet

- **Voice alternatives** (Finnish voice or a beep) were offered; he chose to remove voice.
- **Refresh on wake-up**, to avoid a grey flash after the phone sleeps, was offered and not chosen yet.
- **Other Tarktee layers** in `tram/` that could add value: `detours` (free text), `restrictions_*`, `ice_roads`, `speed_cameras`.
- **The grey top-card title "ANDMED PUUDUVAD"** fits, but at a small size. A two-line version was offered.
