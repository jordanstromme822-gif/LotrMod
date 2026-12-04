#!/usr/bin/env python3
"""Put landmark layers into the page's landmark module (v295, 2026-12-04).

    python3 tools/page/landmarks.py recomp/page/src LAYER.json [LAYER.json ...]

Each LAYER.json is tools/region/landmark.py output (one tall building: picture, shadow, ground samples, level). The
module that draws them (the one holding "const LANDMARKS = [") gets exactly this list; rebuild the page after.
"""
import json, os, re, sys
d = sys.argv[1]
f = next(os.path.join(d, n) for n in sorted(os.listdir(d)) if 'const LANDMARKS = [' in open(os.path.join(d, n), encoding='utf8').read())
s = open(f, encoding='utf8').read()
lays = [json.load(open(p)) for p in sys.argv[2:]]
new = 'const LANDMARKS = [' + ', '.join(json.dumps(L, separators=(',', ':')) for L in lays) + '];\n'
s2, n = re.subn(r'const LANDMARKS = \[.*?\];\n', lambda m: new, s, count=1, flags=re.S)
assert n == 1
open(f, 'w', encoding='utf8').write(s2)
print(os.path.basename(f), 'now holds', len(lays), 'landmark(s):', ', '.join(L.get('name') or str(L['level']) for L in lays))
