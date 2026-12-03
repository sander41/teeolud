#!/usr/bin/env bash
# Teeolud automatic test: syntax, behaviour, layout, reference screens.
# First time:  pip install playwright pillow && python3 -m playwright install chromium
# Run:         bash tests/run.sh            (tests ../index.html, screens go to tests/out)
#              bash tests/run.sh BASELINE   (also a before/after sheet against an older screens folder)
set -e
BASE=""; [ -n "$1" ] && BASE="$(cd "$1" && pwd)"
cd "$(dirname "$0")"
APP="${TEEOLUD_APP:-../index.html}"
python3 - "$APP" <<'P'
import re, sys; h = open(sys.argv[1], encoding='utf-8').read()
open('out_app.js', 'w').write(re.search(r'<script>\n(.*?)</script>', h, re.S).group(1))
P
mkdir -p out
if command -v node >/dev/null; then node --check out_app.js && echo "SYNTAX PASS"; else echo "SYNTAX skipped (no node)"; fi
rm -f out_app.js
python3 drive_test.py > out/drive_test.log 2>&1 || true
grep -E "^(LAYOUT|JS|driving on|watch cleared|DENIED)" out/drive_test.log
python3 reference_screens.py > out/reference.log 2>&1 || true
sed 's/^/REF /' out/reference.log
python3 contact_sheet.py $BASE
if grep -q "FAIL" out/drive_test.log out/reference.log; then echo "RESULT: FAIL (see tests/out/*.log)"; exit 1; fi
echo "RESULT: PASS"
