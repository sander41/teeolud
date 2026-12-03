"""Joins screenshots from tests/out into labelled sheets.
Usage: python3 contact_sheet.py            -> out/sheet-states.png, out/sheet-views.png
       python3 contact_sheet.py BASELINE   -> also out/sheet-before-after.png (BASELINE = folder of older screens)"""
import sys, pathlib
from PIL import Image, ImageDraw, ImageFont
OUT = pathlib.Path(__file__).resolve().parent / 'out'
try: FONT = ImageFont.truetype('DejaVuSans-Bold.ttf', 24)
except OSError: FONT = ImageFont.load_default()
def sheet(items, name, h=900):
    ims = [(l, Image.open(OUT / f'{n}.png')) for n, l in items if (OUT / f'{n}.png').exists()]
    ims = [(l, i.resize((int(i.width * h / i.height), h))) for l, i in ims]
    W = sum(i.width for _, i in ims) + 24 * (len(ims) - 1)
    o = Image.new('RGB', (W, h + 50), 'white'); d = ImageDraw.Draw(o); x = 0
    for l, i in ims: o.paste(i, (x, 50)); d.text((x + 6, 12), l, fill='black', font=FONT); x += i.width + 24
    o.save(OUT / name); print('wrote', OUT / name)
STATES = [('375-A-hazard', 'A hazard + sign'), ('375-C-near', 'B under 1 km'), ('375-B-quiet', 'C OK + data missing'),
          ('375-D-last', 'D last station'), ('375-E-wait-gps', 'E waiting for GPS'), ('375-F-gps-lost', 'F GPS lost')]
VIEWS = [('p1-planning', 'Planning'), ('320-A-hazard', '320 A'), ('320-B-quiet', '320 C'), ('light-A-hazard', 'Light A'), ('light-B-quiet', 'Light C')]
sheet(STATES, 'sheet-states.png'); sheet(VIEWS, 'sheet-views.png')
if len(sys.argv) > 1:
    base = pathlib.Path(sys.argv[1]); h = 820; cols = []
    for n, l in STATES[:1] + STATES[2:3] + STATES[4:5] + VIEWS[1:2]:
        if not (base / f'{n}.png').exists(): continue
        a = Image.open(base / f'{n}.png'); b = Image.open(OUT / f'{n}.png')
        cols.append((l, a.resize((int(a.width * h / a.height), h)), b.resize((int(b.width * h / b.height), h))))
    if not cols: sys.exit('no baseline screens found in ' + str(base))
    W = sum(a.width + b.width + 12 for _, a, b in cols) + 40 * (len(cols) - 1)
    o = Image.new('RGB', (W, h + 90), 'white'); d = ImageDraw.Draw(o); x = 0
    for l, a, b in cols:
        d.text((x, 8), l, fill='black', font=FONT); d.text((x, 48), 'BEFORE', fill=(150, 150, 150), font=FONT)
        d.text((x + a.width + 12, 48), 'AFTER', fill=(42, 125, 63), font=FONT)
        o.paste(a, (x, 90)); o.paste(b, (x + a.width + 12, 90)); x += a.width + b.width + 52
    o.save(OUT / 'sheet-before-after.png'); print('wrote', OUT / 'sheet-before-after.png')
