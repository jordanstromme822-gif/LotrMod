#!/usr/bin/env python3
"""Put the Wold (slot 119, v334) into the page modules, beside tools/page/regions.py and tools/page/mountains.py.

    python3 tools/region/wold_page.py MODULE_DIR WOLD_PACK_DIR V [--update]

As tools/region/westfold_page.py (2026-12-18): its region line (043) and region level (042), the story data for slot 119
(028: banner region, name, screen size and exits), its 3D World entry with its doors and Fangorn's and Edoras' doors
re-pointed (041), Rohan's sky (007, as 108) and light (013). Run it once; after a rebuild --update refreshes the screen
size, exits and 3D World entry.
"""
import json, os, re, sys
d, pdir, V = sys.argv[1], sys.argv[2], sys.argv[3]
info = json.load(open(os.path.join(pdir, 'region.json')))
W, H = info['cells'][0] * 32, info['cells'][1] * 32
def rd(n): return open(os.path.join(d, n), encoding='utf-8', newline='').read()
def wr(n, s): open(os.path.join(d, n), 'w', encoding='utf-8', newline='').write(s)
def once(s, old, new, n):
    assert s.count(old) == 1, ('not exactly once in %s' % n, old[:80]); return s.replace(old, new)
P = json.load(open(os.path.join(pdir, 'wold.pack.json')))
box = {}
for x, y, w, h, lv, ent, *_ in P['doors']:
    b = box.setdefault(lv, [x, y, x + w, y + h]); box[lv] = [min(b[0], x), min(b[1], y), max(b[2], x + w), max(b[3], y + h)]
mid = {lv: ((b[0] + b[2]) // 2, (b[1] + b[3]) // 2) for lv, b in box.items()}
AT = {37: 37, 108: 114, 120: 120}                  # each neighbour's 3D World 'at' screen
k = lambda v, m: max(0, min(1000, round(v * 1000 / m)))
ee = [[0, k(x, W), k(y, H)] for x, y, eid, *_ in P['arrivals']] + [[1, k(x, W), k(y, H), lv] for lv, (x, y) in mid.items()]
wdoors = ', '.join('[%d, %d, %d]' % (x, y, AT[lv]) for lv, (x, y) in mid.items())
entry = '{ at: 119, src: "maps/x/R119.webp?v=%s", w: %d, h: %d, of: { 119: [0, 0] }, doors: [%s] }' % (V, W, H, wdoors)

if '--update' in sys.argv:
    n = '028-gbrhost.js'; s = rd(n)
    s = re.sub(r'"119":\[\d+,\d+\],', '"119":[%d,%d],' % (W, H), s, count=1)
    s = re.sub(r'"119":\[\[0,.*?\]\],', '"119":%s,' % json.dumps(ee, separators=(',', ':')), s, count=1); wr(n, s)
    n = '041-world3djs.html'; s = rd(n)
    s, c = re.subn(r'\{ at: 119, src: "maps/x/R119\.webp\?v=\d+", w: \d+, h: \d+, of: \{ 119: \[0, 0\] \}, doors: \[.*?\] \}', entry, s); assert c == 1
    wr(n, s); print('updated W', W, 'H', H, 'doors', mid, 'EE', ee); sys.exit()

# 043: the region line
n = '043-regionsjs.html'; s = rd(n); assert 'level: 119' not in s
wf = re.search(r'\n    \{ level: 118, name: "Westfold".*\n', s).group(0)
s = once(s, wf, wf + '    { level: 119, name: "Wold", file: "maps/x/R119data.wasm?v=%s", at: 0x%X, size: %d },   // v%s: the Wold and the Entwash vale: Rohan\'s rolling grassland between Fangorn (north-west), Edoras (south) and the Eastfold (east, later), grown from the Rohan levels\' own tiles in the empty slot 119\n'
         % (V, info['base'], info['size'], V), n)
wr(n, s)
# 042: a region level
n = '042-regiondoors.html'; s = rd(n)
s = once(s, ', 121, 118]; window.__caveLevels', ', 121, 118, 119]; window.__caveLevels', n); wr(n, s)
# 028: banner region, name, screen size, exits
n = '028-gbrhost.js'; s = rd(n)
s = once(s, '[118,118,"Westfold"],[119,121,"Amon Sul"]', '[118,118,"Westfold"],[119,119,"Wold"],[120,121,"Amon Sul"]', n)
s = once(s, '"Westfold","Hills","Marsh"', '"Westfold","Wold","Marsh"', n)
s = once(s, 'const SZ = {', 'const SZ = {"119":[%d,%d],' % (W, H), n)
s = once(s, 'const EE = {', 'const EE = {"119":%s,' % json.dumps(ee, separators=(',', ':')), n)
wr(n, s)
# 041: the 3D World entry, and Fangorn's and Edoras' doors now into the Wold
n = '041-world3djs.html'; s = rd(n)
s = re.sub(r'(\{ at: 118, src: "maps/x/R118\.webp[^\n]*?\] \})\];', lambda m: m.group(1) + ',\n    // v%s the Wold: Rohan\'s rolling grassland and the Entwash between Fangorn and Edoras (tools/region/wold.region.json)\n    %s];' % (V, entry), s, count=1)
assert 'at: 119' in s
s = once(s, 'doors: [[296, 7155, 51], [7524, 3100, 114]] }', 'doors: [[296, 7155, 51], [7524, 3100, 119]] }', n)
s = once(s, '[320, 480, 37], [2864, 9760, 32]', '[320, 480, 119], [2864, 9760, 32]', n)
wr(n, s)
# 007: Rohan's sky for slot 119 (as 108)
n = '007-buildgame.js'; s = rd(n)
m = re.search(r'"108":(\[14,"[0-9a-f]+",\["[0-9a-f]+","[0-9a-f]+","[0-9a-f]+","[0-9a-f]+"\]\])', s); assert m and '"119":[14' not in s
s = once(s, m.group(0), m.group(0) + ',"119":' + m.group(1), n); wr(n, s)
# 013: Rohan's light
n = '013-sharp-hd-for-the-wide-view-jordan-2026.js'; s = rd(n)
s = once(s, '107, 109, 110, 112, 114, 118]], ["River & water"', '107, 109, 110, 112, 114, 118, 119]], ["River & water"', n); wr(n, s)
print('W', W, 'H', H, 'doors', mid, 'EE', ee)
