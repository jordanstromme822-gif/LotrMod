#!/usr/bin/env python3
"""Put the Druadan Forest road (slot 118, shared with the Westfold, v336) into the page modules.

    python3 tools/region/druadan_page.py MODULE_DIR DRUADAN_PACK_DIR V [--update]

The first region that shares a level slot (tools/region/banks.py, 043 'entries'/'tab'). Slot 118 is the Westfold's;
the Druadan road is picked when the hero arrives by entry 3 (from Anorien) or 4 (from the Pelennor). The page's maps,
banner and sky are keyed by level, so the road gets a screen of its own, 218 (a number no level uses):
  043  its region line (level 118, screen 218, file R118d), after the Westfold's; window.__screenOf(lv) gives the
       screen a level shows as now (a shared slot's pick, else the level)
  028  banner region and name for screen 218, its picture size and its exits (SZ, EE), and __lvName by __screenOf
  044  the region banner by __screenOf
  041  its 3D World entry (at 218) with its doors, and Anorien's and Mindolluin's road doors re-pointed to it
  025  mountain layers carry 'region' when their slot is shared: a layer draws only while its region is picked
       (the Westfold's layer gets region "Westfold"; the road's own comes from tools/page/mountains.py --region)
  014  the sky: a region's 'sky' (a level number, or null for the palette's own) stands in for its slot's
Run it once; after a rebuild --update refreshes the screen size, exits and 3D World entry.
"""
import json, os, re, sys
d, pdir, V = sys.argv[1], sys.argv[2], sys.argv[3]
SCR = 218
info = json.load(open(os.path.join(pdir, 'region.json')))
W, H = info['cells'][0] * 32, info['cells'][1] * 32
def rd(n): return open(os.path.join(d, n), encoding='utf-8', newline='').read()
def wr(n, s): open(os.path.join(d, n), 'w', encoding='utf-8', newline='').write(s)
def once(s, old, new, n):
    assert s.count(old) == 1, ('not exactly once in %s' % n, old[:80]); return s.replace(old, new)
P = json.load(open(os.path.join(pdir, 'druadan.pack.json')))
box = {}
for x, y, w, h, lv, ent, *_ in P['doors']:
    b = box.setdefault(lv, [x, y, x + w, y + h]); box[lv] = [min(b[0], x), min(b[1], y), max(b[2], x + w), max(b[3], y + h)]
mid = {lv: ((b[0] + b[2]) // 2, (b[1] + b[3]) // 2) for lv, b in box.items()}
AT = {90: 90, 103: 103}                     # each neighbour's 3D World 'at' screen
k = lambda v, m: max(0, min(1000, round(v * 1000 / m)))
ee = [[0, k(x, W), k(y, H)] for x, y, eid, *_ in P['arrivals']] + [[1, k(x, W), k(y, H), lv] for lv, (x, y) in mid.items()]
wdoors = ', '.join('[%d, %d, %d]' % (x, y, AT[lv]) for lv, (x, y) in mid.items())
entry = '{ at: %d, region: "Druadan", src: "maps/x/R118d.webp?v=%s", w: %d, h: %d, of: { %d: [0, 0] }, doors: [%s] }' % (SCR, V, W, H, SCR, wdoors)

if '--update' in sys.argv:
    n = '028-gbrhost.js'; s = rd(n)
    s = re.sub(r'"%d":\[\d+,\d+\],' % SCR, '"%d":[%d,%d],' % (SCR, W, H), s, count=1)
    s = re.sub(r'"%d":\[\[0,.*?\]\],' % SCR, '"%d":%s,' % (SCR, json.dumps(ee, separators=(',', ':'))), s, count=1); wr(n, s)
    n = '041-world3djs.html'; s = rd(n)
    s, c = re.subn(r'\{ at: %d, region: "Druadan", src: "maps/x/R118d\.webp\?v=\d+", w: \d+, h: \d+, of: \{ %d: \[0, 0\] \}, doors: \[.*?\] \}' % (SCR, SCR), entry, s); assert c == 1
    wr(n, s); print('updated W', W, 'H', H, 'doors', mid, 'EE', ee); sys.exit()

# 043: the region line and __screenOf
n = '043-regionsjs.html'; s = rd(n); assert 'name: "Druadan"' not in s
wf = re.search(r'\n    \{ level: 118, name: "Westfold".*\n', s).group(0)
s = once(s, wf, wf + '    { level: 118, name: "Druadan", screen: %d, sky: null, file: "maps/x/R118ddata.wasm?v=%s", at: 0x%X, size: %d },   // v%s: the Druadan Forest road (shares slot 118 with the Westfold, picked by arrival entries 3 and 4): the Great West Road from Anorien (west) under Amon Din along the Druadan Forest to the Pelennor by Mindolluin (east), with the Stonewain Valley\'s hidden road; Mindolluin\'s own tiles (tools/region/druadan_gen.py)\n'
         % (SCR, V, info['base'], info['size'], V), n)
s = once(s, '''  // wait: the region the game starts in is in before returning''',
         '''  // v336: the screen a level shows as now on the maps and the banner (a shared slot's region may have its own, 'screen')
  window.__screenOf = (lv) => { const r = window.__regionOf(lv); return r && r.screen != null ? r.screen : lv; };
  // wait: the region the game starts in is in before returning''', n)
wr(n, s)
# 028: banner region, name, screen size, exits; __lvName by the screen
n = '028-gbrhost.js'; s = rd(n)
s = once(s, '[118,118,"Westfold"],', '[118,118,"Westfold"],[%d,%d,"Druadan Forest"],' % (SCR, SCR), n)
s = once(s, '        const region = (l) =>', '        NAMES[%d] = "Great West Road";   // v336: the Druadan Forest road\'s screen (slot 118 shared with the Westfold, 043 \'screen\')\n        const region = (l) =>' % SCR, n)
s = once(s, 'window.__lvName = (l) => [region(l), NAMES[l] || ""];',
         'window.__lvName = (l) => { try { if (window.__screenOf) l = window.__screenOf(l); } catch (e) {} return [region(l), NAMES[l] || ""]; };', n)
s = once(s, 'const SZ = {', 'const SZ = {"%d":[%d,%d],' % (SCR, W, H), n)
s = once(s, 'const EE = {', 'const EE = {"%d":%s,' % (SCR, json.dumps(ee, separators=(',', ':'))), n)
wr(n, s)
# 044: the region banner by the screen
n = '044-seamlessjs.html'; s = rd(n)
s = once(s, 'const regionName = (l) => { try { const D = window.__smData; return (D && D.region && D.region(l)) || ""; } catch (e) { return ""; } };',
         'const regionName = (l) => { try { const D = window.__smData; if (window.__screenOf) l = window.__screenOf(l); return (D && D.region && D.region(l)) || ""; } catch (e) { return ""; } };   // v336: a shared slot by its picked region\'s screen', n)
wr(n, s)
# 041: the 3D World entry; Anorien's east road and Mindolluin's north road now lead into it
n = '041-world3djs.html'; s = rd(n)
s = re.sub(r'(\{ at: 120, src: "maps/x/R120\.webp[^\n]*?\] \})\];', lambda m: m.group(1) + ',\n    // v%s the Druadan Forest road: the Great West Road from Anorien to the Pelennor under the Druadan Forest (slot 118, shared; tools/region/druadan.region.json)\n    %s];' % (V, entry), s, count=1)
assert 'region: "Druadan"' in s
s = once(s, '{ at: 118, src:', '{ at: 118, region: "Westfold", src:', n)
s = once(s, 'doors: [[320, 1700, 120], [4768, 1640, 103]] }', 'doors: [[320, 1700, 120], [4768, 1640, %d]] }' % SCR, n)
s = once(s, 'doors: [[4496, 536, 90], [3366, 6936, 97]] }', 'doors: [[4496, 536, %d], [3366, 6936, 97]] }' % SCR, n)
wr(n, s)
# 025: a mountain layer of a shared slot draws only while its region is picked
n = '025-v255-isengard-s-mountains.js'; s = rd(n)
s = once(s, '"bin":"maps/x/M118data.wasm', '"region":"Westfold","bin":"maps/x/M118data.wasm', n)
s = once(s, "|| r32(0x41B0) !== 1) return;   // 'also': the other slots that load the region (Edoras: 109, 113)",
         "|| r32(0x41B0) !== 1) return;   // 'also': the other slots that load the region (Edoras: 109, 113)\n"
         "      if (O.region && window.__regionOf) { const rg = window.__regionOf(H8b[iw + 0x4174]); if (rg && rg.name !== O.region) return; }   // v336: a shared slot's layer, only while its region is picked", n)
wr(n, s)
# 014: the sky by the picked region
n = '014-v247-sky-through-the-day.js'; s = rd(n)
s = once(s, 'const s = st === 1 ? get(lv) : null; if (!s) return;',
         'let sk = lv; try { const rg = window.__regionOf && window.__regionOf(lv); if (rg && "sky" in rg) sk = rg.sky; } catch (e) {}   // v336: a shared slot\'s region may keep its own palette\'s sky (null)\n'
         '        const s = st === 1 && sk != null ? get(sk) : null; if (!s) return;', n)
wr(n, s)
print('W', W, 'H', H, 'doors', mid, 'EE', ee)
