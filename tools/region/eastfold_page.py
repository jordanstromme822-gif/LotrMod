#!/usr/bin/env python3
"""Put the Eastfold (slot 120, v335) into the page modules, beside tools/page/regions.py and tools/page/mountains.py.

    python3 tools/region/eastfold_page.py MODULE_DIR EASTFOLD_PACK_DIR V [--update]

As tools/region/wold_page.py (2026-12-18): its region line (043) and region level (042), the story data for slot 120
(028: banner region, name, screen size and exits), its 3D World entry with its doors, and Edoras' and Anorien's Great
West Road doors re-pointed to it (041; the Wold's east door comes from wold_page.py --update), Rohan's sky (007, as 108)
and light (013). Run it once; after a rebuild --update refreshes the screen size, exits and 3D World entry.
"""
import json, os, re, sys
d, pdir, V = sys.argv[1], sys.argv[2], sys.argv[3]
info = json.load(open(os.path.join(pdir, 'region.json')))
W, H = info['cells'][0] * 32, info['cells'][1] * 32
def rd(n): return open(os.path.join(d, n), encoding='utf-8', newline='').read()
def wr(n, s): open(os.path.join(d, n), 'w', encoding='utf-8', newline='').write(s)
def once(s, old, new, n):
    assert s.count(old) == 1, ('not exactly once in %s' % n, old[:80]); return s.replace(old, new)
P = json.load(open(os.path.join(pdir, 'eastfold.pack.json')))
box = {}
for x, y, w, h, lv, ent, *_ in P['doors']:
    b = box.setdefault(lv, [x, y, x + w, y + h]); box[lv] = [min(b[0], x), min(b[1], y), max(b[2], x + w), max(b[3], y + h)]
mid = {lv: ((b[0] + b[2]) // 2, (b[1] + b[3]) // 2) for lv, b in box.items()}
AT = {108: 114, 90: 90, 119: 119}          # each neighbour's 3D World 'at' screen
k = lambda v, m: max(0, min(1000, round(v * 1000 / m)))
ee = [[0, k(x, W), k(y, H)] for x, y, eid, *_ in P['arrivals']] + [[1, k(x, W), k(y, H), lv] for lv, (x, y) in mid.items()]
wdoors = ', '.join('[%d, %d, %d]' % (x, y, AT[lv]) for lv, (x, y) in mid.items())
entry = '{ at: 120, src: "maps/x/R120.webp?v=%s", w: %d, h: %d, of: { 120: [0, 0] }, doors: [%s] }' % (V, W, H, wdoors)

if '--update' in sys.argv:
    n = '028-gbrhost.js'; s = rd(n)
    s = re.sub(r'"120":\[\d+,\d+\],', '"120":[%d,%d],' % (W, H), s, count=1)
    s = re.sub(r'"120":\[\[0,.*?\]\],', '"120":%s,' % json.dumps(ee, separators=(',', ':')), s, count=1); wr(n, s)
    n = '041-world3djs.html'; s = rd(n)
    s, c = re.subn(r'\{ at: 120, src: "maps/x/R120\.webp\?v=\d+", w: \d+, h: \d+, of: \{ 120: \[0, 0\] \}, doors: \[.*?\] \}', entry, s); assert c == 1
    wr(n, s); print('updated W', W, 'H', H, 'doors', mid, 'EE', ee); sys.exit()

# 043: the region line
n = '043-regionsjs.html'; s = rd(n); assert 'level: 120' not in s
wf = re.search(r'\n    \{ level: 119, name: "Wold".*\n', s).group(0)
s = once(s, wf, wf + '    { level: 120, name: "Eastfold", file: "maps/x/R120data.wasm?v=%s", at: 0x%X, size: %d },   // v%s: the Eastfold: Rohan\'s farmland and low hills under the White Mountains, the Great West Road from Edoras (west) past the Firien Wood to the Mering Stream and Anorien (east), the Wold to the north; grown from the Rohan levels\' own tiles in the empty slot 120\n'
         % (V, info['base'], info['size'], V), n)
wr(n, s)
# 042: a region level
n = '042-regiondoors.html'; s = rd(n)
s = once(s, ', 118, 119]; window.__caveLevels', ', 118, 119, 120]; window.__caveLevels', n); wr(n, s)
# 028: banner region, name, screen size, exits
n = '028-gbrhost.js'; s = rd(n)
s = once(s, '[119,119,"Wold"],[120,121,"Amon Sul"]', '[119,119,"Wold"],[120,120,"Eastfold"],[121,121,"Amon Sul"]', n)
s = once(s, '"Wold","Marsh"', '"Wold","Eastfold"', n)
s = once(s, 'const SZ = {', 'const SZ = {"120":[%d,%d],' % (W, H), n)
s = once(s, 'const EE = {', 'const EE = {"120":%s,' % json.dumps(ee, separators=(',', ':')), n)
wr(n, s)
# 041: the 3D World entry, and Edoras' and Anorien's Great West Road doors now into the Eastfold
n = '041-world3djs.html'; s = rd(n)
s = re.sub(r'(\{ at: 119, src: "maps/x/R119\.webp[^\n]*?\] \})\];', lambda m: m.group(1) + ',\n    // v%s the Eastfold: farmland under the White Mountains, the Great West Road from Edoras to Anorien (tools/region/eastfold.region.json)\n    %s];' % (V, entry), s, count=1)
assert 'at: 120' in s
s = once(s, '[2864, 9760, 32], [4896, 6440, 90]] }', '[2864, 9760, 32], [4896, 6440, 120]] }', n)
s = once(s, 'doors: [[320, 1700, 114], [4768, 1640, 103]] }', 'doors: [[320, 1700, 120], [4768, 1640, 103]] }', n)
wr(n, s)
# 007: Rohan's sky for slot 120 (as 108)
n = '007-buildgame.js'; s = rd(n)
m = re.search(r'"108":(\[14,"[0-9a-f]+",\["[0-9a-f]+","[0-9a-f]+","[0-9a-f]+","[0-9a-f]+"\]\])', s); assert m and '"120":[14' not in s
s = once(s, m.group(0), m.group(0) + ',"120":' + m.group(1), n); wr(n, s)
# 013: Rohan's light
n = '013-sharp-hd-for-the-wide-view-jordan-2026.js'; s = rd(n)
s = once(s, '114, 118, 119]], ["River & water"', '114, 118, 119, 120]], ["River & water"', n); wr(n, s)
print('W', W, 'H', H, 'doors', mid, 'EE', ee)
