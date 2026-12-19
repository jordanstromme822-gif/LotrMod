#!/usr/bin/env python3
"""Put Mordor's links (the Morgai, slot 119; the plain of Gorgoroth, slot 120; v340) into the page modules.

    python3 tools/region/mordor_page.py MODULE_DIR WORK_DIR V [--update]

WORK_DIR holds the build folders morgai, gplain, cirith, gorgoroth and doom. As tools/region/osgiliath_page.py:
  043  each region line (its slot, screen 222 / 223, sky null, file R119m / R120g), after its slot's other sharers
  028  banner region and name for each screen, its picture size and exits (SZ, EE)
  041  each 3D World entry with its doors; Cirith Ungol's new east door (Morgai), Gorgoroth's Orc Road west door
       (re-pointed: Morgai) and its new south door (the plain), Mount Doom's west door (re-pointed: the plain)
Run it once; after a rebuild --update refreshes the screen sizes, exits and 3D World entries.
"""
import json, os, re, sys
d, wdir, V = sys.argv[1:4]
R = {'morgai': dict(name='Morgai', scr=222, slot=119, file='R119m', after='Lebennin', banner='Morgai', title='The Morgai',
                    note='the Morgai (shares slot 119 with the Wold and Lebennin, picked by arrival entries 5 and 6): the trough between the Ephel Duath and the Morgai, from the Cirith Campsite to the Orc Road; the Gorgoroth levels\\\' own ash'),
     'gplain': dict(name='Gorgoroth plain', scr=223, slot=120, file='R120g', after='Foothills', banner='Gorgoroth', title='Plain of Gorgoroth',
                    note='the plain of Gorgoroth (shares slot 120 with the Eastfold and the southern foothills, picked by arrival entries 5 and 6): the open ash from the Gorgoroth Campsite to the Foot of Mount Doom; the Mount Doom levels\\\' own ash')}
def rd(n): return open(os.path.join(d, n), encoding='utf-8', newline='').read()
def wr(n, s): open(os.path.join(d, n), 'w', encoding='utf-8', newline='').write(s)
def once(s, old, new, n):
    assert s.count(old) == 1, ('not exactly once in %s' % n, old[:80]); return s.replace(old, new)
def mids(P, lv=None):
    box = {}
    for x, y, w, h, l, ent, *_ in P['doors']:
        if lv is not None and l != lv: continue
        b = box.setdefault(l, [x, y, x + w, y + h]); box[l] = [min(b[0], x), min(b[1], y), max(b[2], x + w), max(b[3], y + h)]
    return {l: ((b[0] + b[2]) // 2, (b[1] + b[3]) // 2) for l, b in box.items()}
k = lambda v, m: max(0, min(1000, round(v * 1000 / m)))
def entry_of(which):
    c = R[which]; pdir = os.path.join(wdir, which, 'pack')
    info = json.load(open(os.path.join(pdir, 'region.json'))); W, H = info['cells'][0] * 32, info['cells'][1] * 32
    P = json.load(open(os.path.join(pdir, which + '.pack.json'))); mid = mids(P)
    ee = [[0, k(x, W), k(y, H)] for x, y, *_ in P['arrivals']] + [[1, k(x, W), k(y, H), lv] for lv, (x, y) in mid.items()]
    wd = ', '.join('[%d, %d, %d]' % (x, y, lv) for lv, (x, y) in mid.items())
    e = '{ at: %d, region: "%s", src: "maps/x/%s.webp?v=%s", w: %d, h: %d, of: { %d: [0, 0] }, doors: [%s] }' % (c['scr'], c['name'], c['file'], V, W, H, c['scr'], wd)
    return info, W, H, ee, e
if '--update' in sys.argv:
    for which, c in R.items():
        info, W, H, ee, e = entry_of(which)
        n = '028-gbrhost.js'; s = rd(n)
        s = re.sub(r'"%d":\[\d+,\d+\],' % c['scr'], '"%d":[%d,%d],' % (c['scr'], W, H), s, count=1)
        s = re.sub(r'"%d":\[\[0,.*?\]\],' % c['scr'], '"%d":%s,' % (c['scr'], json.dumps(ee, separators=(',', ':'))), s, count=1); wr(n, s)
        n = '041-world3djs.html'; s = rd(n)
        s, cnt = re.subn(r"\{ at: %d, region: \"%s\", src: [^\n]*?, doors: \[[^\n]*?\]\] \}" % (c["scr"], c["name"]), e, s, count=1); assert cnt == 1; wr(n, s)
    print('updated'); sys.exit()
for which, c in R.items():
    info, W, H, ee, e = entry_of(which)
    n = '043-regionsjs.html'; s = rd(n); assert 'name: "%s"' % c['name'] not in s
    prev = re.search(r'\n    \{ level: %d, name: "%s".*\n' % (c['slot'], c['after']), s).group(0)
    s = once(s, prev, prev + '    { level: %d, name: "%s", screen: %d, sky: null, file: "maps/x/%sdata.wasm?v=%s", at: 0x%X, size: %d },   // v%s: %s (tools/region/mordor_gen.py)\n'
             % (c['slot'], c['name'], c['scr'], c['file'], V, info['base'], info['size'], V, c['note']), n)
    wr(n, s)
    n = '028-gbrhost.js'; s = rd(n)
    s = once(s, '[221,221,"Ithilien"],', '[221,221,"Ithilien"],[%d,%d,"%s"],' % (c['scr'], c['scr'], c['banner']), n)
    s = once(s, '        const region = (l) =>', '        NAMES[%d] = "%s";   // v%s: %s\'s screen (slot %d shared, 043 \'screen\')\n        const region = (l) =>' % (c['scr'], c['title'], V, c['name'], c['slot']), n)
    s = once(s, 'const SZ = {', 'const SZ = {"%d":[%d,%d],' % (c['scr'], W, H), n)
    s = once(s, 'const EE = {', 'const EE = {"%d":%s,' % (c['scr'], json.dumps(ee, separators=(',', ':'))), n)
    wr(n, s)
    n = '041-world3djs.html'; s = rd(n)
    s, cnt = re.subn(r'(\{ at: 221, region: "Osgiliath", src: [^\n]*?\] \})\];', lambda m: m.group(1) + ',\n    // v%s %s (slot %d, shared; tools/region/%s.region.json)\n    %s];' % (V, c['title'], c['slot'], which, e), s, count=1)
    if not cnt:   # the Morgai went in first: after it
        s, cnt = re.subn(r'(\{ at: 222, region: "Morgai", src: [^\n]*?\] \})\];', lambda m: m.group(1) + ',\n    // v%s %s (slot %d, shared; tools/region/%s.region.json)\n    %s];' % (V, c['title'], c['slot'], which, e), s, count=1)
    assert cnt == 1; wr(n, s)
# the neighbours' doors in the 3D World
P = lambda w: json.load(open(os.path.join(wdir, w, 'pack', w + '.pack.json')))
n = '041-world3djs.html'; s = rd(n)
cx, cy = mids(P('cirith'), 119)[119]
s = once(s, '[4292, 1721, 40]] }', '[4292, 1721, 40], [%d, %d, 222]] }' % (cx, cy), n)
gx, gy = mids(P('gorgoroth'), 119)[119]; sx_, sy_ = mids(P('gorgoroth'), 120)[120]
s = once(s, 'doors: [[344, 1078, 7], [7121, 4432, 26]] }', 'doors: [[%d, %d, 222], [7121, 4432, 26], [%d, %d, 223]] }' % (gx, gy, sx_, sy_), n)
dx_, dy_ = mids(P('doom'), 120)[120]
s = once(s, 'doors: [[404, 3870, 40]] }', 'doors: [[%d, %d, 223]] }' % (dx_, dy_), n)
wr(n, s)
print('Cirith door', (cx, cy), 'Gorgoroth doors', (gx, gy), (sx_, sy_), 'Doom door', (dx_, dy_))
