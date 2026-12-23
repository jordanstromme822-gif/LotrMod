#!/usr/bin/env python3
"""Put Orthanc's window bands into the page (v348, 2026-12-23).

    python3 tools/page/orthanc_windows.py recomp/page/src WINDOWS_DIR

WINDOWS_DIR is tools/region/orthanc_windows.py's output (windows.json, band-N.png). The module that draws the landmark
layers (the one holding "const LANDMARKS = [") gets `const ORTHANC_WINDOWS = {layer, bands: [{floor, rect, png}]}` on the
line after LANDMARKS (replaced if there); each png is a layer-sized band, base64 (as LANDMARKS' layers). Rebuild the page after.
"""
import base64, json, os, re, sys
d, wd = sys.argv[1], sys.argv[2]
f = next(os.path.join(d, n) for n in sorted(os.listdir(d)) if 'const LANDMARKS = [' in open(os.path.join(d, n), encoding='utf8').read())
W = json.load(open(os.path.join(wd, 'windows.json')))
bands = [{'floor': b['floor'], 'rect': b['region_rect'],
          'png': base64.b64encode(open(os.path.join(wd, 'band-%d.png' % i), 'rb').read()).decode()}
         for i, b in enumerate(W['bands'])]
line = '    const ORTHANC_WINDOWS = ' + json.dumps({'layer': W['layer'], 'bands': bands}, separators=(',', ':')) + ';\n'
s = open(f, encoding='utf8', newline='').read()
s = re.sub(r'    const ORTHANC_WINDOWS = .*?;\n', '', s, count=1)
i = s.index('const LANDMARKS = ['); i = s.index('\n', i) + 1
s = s[:i] + line + s[i:]
open(f, 'w', encoding='utf8', newline='').write(s)
print(os.path.basename(f), len(bands), 'bands', len(line), 'bytes')
