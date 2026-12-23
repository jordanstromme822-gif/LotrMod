#!/usr/bin/env python3
"""Put the Westfold (slot 118, v332) into the page modules, beside tools/page/regions.py and tools/page/mountains.py.

    python3 tools/region/westfold_page.py MODULE_DIR WESTFOLD_PACK_DIR V

What only a new region in an empty slot needs (2026-12-17): its region line (043) and region level (042), the story
data for slot 118 (028: banner region, name, screen size and exits, so the 3D World has a screen to place it from), its
3D World entry with its doors and the neighbours' doors re-pointed (041), Rohan's sky keyframes (007 __LORE.sky, as
108) and Rohan's light (013 'Plains' look group). Run it once; it refuses to add a second Westfold.
After a rebuild: --update (screen size, exits, 3D World entry), --r51 too for Isengard's picture.
"""
import json, os, re, sys
d, pdir, V = sys.argv[1], sys.argv[2], sys.argv[3]
info = json.load(open(os.path.join(pdir, 'region.json')))
W, H = info['cells'][0] * 32, info['cells'][1] * 32
def rd(n): return open(os.path.join(d, n), encoding='utf-8', newline='').read()
def wr(n, s): open(os.path.join(d, n), 'w', encoding='utf-8', newline='').write(s)
def once(s, old, new, n):
    assert s.count(old) == 1, ('not exactly once in %s' % n, old[:80]); return s.replace(old, new)

# the region's doors, one per pass (the boxes of a pass stand together): centre of each target's boxes, part 1
doors = {}
for part, (x, y), lv, ent in info['doors']:
    if part == 1: doors.setdefault(lv, []).append((x, y))
P = json.load(open(os.path.join(pdir, 'westfold.pack.json')))
box = {}
for x, y, w, h, lv, ent, *_ in P['doors']:
    b = box.setdefault(lv, [x, y, x + w, y + h]); box[lv] = [min(b[0], x), min(b[1], y), max(b[2], x + w), max(b[3], y + h)]
mid = {lv: ((b[0] + b[2]) // 2, (b[1] + b[3]) // 2) for lv, b in box.items()}
AT = {46: 46, 108: 114, 51: 51}            # each neighbour's 3D World 'at' screen
k = lambda v, m: max(0, min(1000, round(v * 1000 / m)))
ee = [[0, k(x, W), k(y, H)] for x, y, eid, *_ in P['arrivals']] + [[1, k(x, W), k(y, H), lv] for lv, (x, y) in mid.items()]
wdoors = ', '.join('[%d, %d, %d]' % (x, y, AT[lv]) for lv, (x, y) in mid.items())

if '--update' in sys.argv:   # v333: the Westfold rebuilt (grown): its screen size and exits (028) and its 3D World entry (041)
    n = '028-gbrhost.js'; s = rd(n)
    s = re.sub(r'"118":\[\d+,\d+\],', '"118":[%d,%d],' % (W, H), s, count=1)
    s = re.sub(r'const EE = \{"118":\[.*?\]\],', 'const EE = {"118":%s,' % json.dumps(ee, separators=(',', ':')), s, count=1); wr(n, s)
    n = '041-world3djs.html'; s = rd(n)
    s, c = re.subn(r'\{ at: 118, (?:region: "Westfold", )?src: "maps/x/R118\.webp\?v=\d+", w: \d+, h: \d+, of: \{ 118: \[0, 0\] \}, doors: \[.*?\] \}',
                   '{ at: 118, region: "Westfold", src: "maps/x/R118.webp?v=%s", w: %d, h: %d, of: { 118: [0, 0] }, doors: [%s] }' % (V, W, H, wdoors), s); assert c == 1
    if '--r51' in sys.argv: s, c = re.subn(r'maps/x/R51\.webp\?v=\d+', 'maps/x/R51.webp?v=%s' % V, s); assert c == 1   # Isengard's picture with the Westfold road
    wr(n, s); print('updated W', W, 'H', H, 'doors', mid, 'EE', ee); sys.exit()

# 043: the region line (tools/page/regions.py then keeps its size and ?v= current)
n = '043-regionsjs.html'; s = rd(n); assert 'level: 118' not in s
amon = re.search(r'\n    \{ level: 121, name: "Amon Sul".*\n', s).group(0)
s = once(s, amon, amon + '    { level: 118, name: "Westfold", file: "maps/x/R118data.wasm?v=%s", at: 0x%X, size: %d },   // v%s: the Westfold: Rohan\'s grassland between Helm\'s Deep (west), Isengard (north) and Edoras (east), grown from the Rohan levels\' own tiles in the empty slot 118; its roads join the three passes\n'
         % (V, info['base'], info['size'], V), n)
wr(n, s)

# 042: a region level (its doors change regions)
n = '042-regiondoors.html'; s = rd(n)
s = once(s, ', 121]; window.__caveLevels', ', 121, 118]; window.__caveLevels', n); wr(n, s)

# 028: banner region, name, screen size, exits (0-1000 of the screen) and entries
n = '028-gbrhost.js'; s = rd(n)
s = once(s, '[118,121,"Amon Sul"]', '[118,118,"Westfold"],[119,121,"Amon Sul"]', n)
nm = json.loads(re.search(r'const NAMES = (\[.*?\]);', s).group(1)); assert nm[118:121] == ['Campsite', 'Hills', 'Marsh']
s = once(s, '"Campsite","Hills","Marsh"', '"Westfold","Hills","Marsh"', n)
s = once(s, 'const SZ = {', 'const SZ = {"118":[%d,%d],' % (W, H), n)
s = once(s, 'const EE = {', 'const EE = {"118":%s,' % json.dumps(ee, separators=(',', ':')), n)
wr(n, s)

# 041: the 3D World entry with its doors, and the neighbours' doors now into the Westfold
n = '041-world3djs.html'; s = rd(n)
s = once(s, '{ at: 121, src: "maps/x/R121.webp?v=331", w: 1952, h: 1888, of: { 121: [736, 96] }, doors: [] }];',
         '{ at: 121, src: "maps/x/R121.webp?v=331", w: 1952, h: 1888, of: { 121: [736, 96] }, doors: [] },\n'
         '    // v%s the Westfold: Rohan\'s grassland between Helm\'s Deep, Isengard and Edoras, its roads joining the three passes (tools/region/westfold.region.json)\n'
         '    { at: 118, src: "maps/x/R118.webp?v=%s", w: %d, h: %d, of: { 118: [0, 0] }, doors: [%s] }];' % (V, V, W, H, wdoors), n)
s = once(s, 'doors: [[308, 2234, 51], [5804, 4230, 114]] }', 'doors: [[308, 2234, 51], [5804, 4230, 118]] }', n)
s = once(s, 'doors: [[320, 5060, 46], [320, 480, 37],', 'doors: [[320, 5060, 118], [320, 480, 37],', n)
s = once(s, 'doors: [[6360, 6210, 37], [4286, 15976, 46]] }', 'doors: [[6360, 6210, 37], [4286, 15976, 46], [4930, 15850, 118]] }', n)
wr(n, s)

# 007: Rohan's sky through the day for slot 118 (the same keyframes as Edoras, 108)
n = '007-buildgame.js'; s = rd(n)
m = re.search(r'"108":(\[14,"[0-9a-f]+",\["[0-9a-f]+","[0-9a-f]+","[0-9a-f]+","[0-9a-f]+"\]\])', s); assert m and '"118":' not in s[m.start() - 20000:m.end() + 20000]
s = once(s, m.group(0), m.group(0) + ',"118":' + m.group(1), n); wr(n, s)

# 013: Rohan's light (the 'Plains' look group, as 109, 110, 112, 114)
n = '013-sharp-hd-for-the-wide-view-jordan-2026.js'; s = rd(n)
s = once(s, '107, 109, 110, 112, 114]], ["River & water"', '107, 109, 110, 112, 114, 118]], ["River & water"', n); wr(n, s)
print('W', W, 'H', H, 'doors', mid, 'EE', ee)
