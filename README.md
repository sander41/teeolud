# Teeolud tests

Automatic checks for `index.html`. They run in a headless browser with **sample data**: every outside service (HeiGIT, Tarktee, CARTO) is replaced by fixed test responses, so results don't depend on today's weather or network.

## Setup (once)

```bash
pip install playwright pillow
python3 -m playwright install chromium
```

Node.js is optional. With Node installed, the run also checks JavaScript syntax.

## Run

From the repo root:

```bash
bash tests/run.sh                    # test index.html, screens to tests/out/
bash tests/run.sh tests/baseline     # same + before/after sheet against the saved reference screens
```

Ends with `RESULT: PASS` or `RESULT: FAIL` (details in `tests/out/*.log`).

## What is checked

| File | What it does |
|---|---|
| `drive_test.py` | Behaviour on a mocked route (Tallinn→Tartu style line) |
| `reference_screens.py` | Fixed sample data covering every screen state, at 375 px, 320×490 px (small phone) and in light mode |
| `contact_sheet.py` | Joins screenshots into `sheet-states.png`, `sheet-views.png` and, with a baseline, `sheet-before-after.png` |
| `baseline/` | Reference screens of the version from 3 Dec 2026 |

`drive_test.py` covers:

- driving starts with one tap
- passed stations never come back (including GPS jitter backwards)
- signs: direction filter, gantry records merged (speed + warning)
- warnings ahead: Waze, accidents, road-user reports
- leaving the route for 20 s → new route
- Lõpeta stops GPS tracking
- denied location → clear message
- **layout:** no text cut off or overflowing in any driving card, nothing off screen

## Screen states in the reference set

| ID | State |
|---|---|
| A | Ice risk on top, sign 70 + Libe tee, accident and Waze ahead |
| B | Next station under 1 km |
| C | Top station OK, a station with old data, sign 90 + Loomad teel |
| D | Last station, no signs, no warnings |
| E | Waiting for GPS (grey) |
| F | GPS lost (grey) |

## Workflow for changes

1. Change `index.html`.
2. Run `bash tests/run.sh tests/baseline`.
3. Look at `tests/out/sheet-before-after.png`. Check that the requested changes are there and that nothing else changed.
4. When approved, copy the new screens over the baseline: `cp tests/out/{375,320,light}-*.png tests/out/p1-planning.png tests/baseline/`.

## Offline use

If unpkg or Google Fonts can't be reached, point the tests to local copies:

- `TEEOLUD_LEAFLET` = folder with `leaflet.js` and `leaflet.css` (npm `leaflet`, `dist/`)
- `TEEOLUD_FONTS` = npm `@fontsource/nunito` `files/` folder

## Test data positions

Test points are converted to EPSG:3301 with the same Lambert projection Tarktee uses (`to3301()` in the scripts). If Tarktee changes a field name, update the mock responses in both scripts. ARCHITECTURE.md lists the fields.
