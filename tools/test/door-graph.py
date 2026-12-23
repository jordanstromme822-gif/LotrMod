#!/usr/bin/env python3
"""Static check of every walked door between regions (2026-12-22, Phase 2 "Step 4"), and the door list that
tools/test/door-walk.js walks in the Wide engine.

  python3 tools/test/door-graph.py [WORKROOT] [--json OUT]

For each region (tools/region/*.pack.json, the slot and entries the page's 043-regionsjs.html gives it):
  - every door (x, y, w, h, level, entry) leads to a region the page loads for that level AND that entry (a shared
    slot such as 118 picks its region by the entry: Westfold 0-2, Druadan 3-4, Osgiliath 5-8);
  - that region has an arrival with that entry (pack.py asserts, when it builds the region, that both players'
    arrival spots are walkable; door-walk.js checks it in the running game);
  - the way back: the target region has a door into this region's slot with one of this region's entries
    (a one-way door is listed, not failed: story doors such as the Paths' exits can be one-way).
Doors that only lead to plain levels (not regions) are listed as 'level' and walked as level changes.
"""
import json, os, re, sys, glob, pickle
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ROOT = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith('--') else 'C:/Users/jorda/lotrmod-work'
OUT = sys.argv[sys.argv.index('--json') + 1] if '--json' in sys.argv else None
sys.path.insert(0, os.path.join(R, 'tools', 'region'))

packs = {}
for f in sorted(glob.glob(os.path.join(R, 'tools/region/*.pack.json'))):
    P = json.load(open(f, encoding='utf-8')); n = os.path.basename(f)[:-10]
    if 'slot' in P: packs[n] = P
# a door (level, entry) goes to the region whose slot or alias slot is the level; a shared slot (118, 119, 120: three
# regions each) picks the region whose arrivals hold the entry, as the page's 'entries' do
def region_for(level, entry):
    c = [n for n, P in packs.items() if P['slot'] == level or level in [a['slot'] for a in P.get('aliases', [])]]
    if len(c) > 1: c = [n for n in c if entry in {a[2] for a in packs[n].get('arrivals', [])}] or c[:0]
    return c[0] if c else None
grid = {}
def walkable(n, x, y):
    if n not in grid:
        grid[n] = None
        for step in ('forest', 'zonefit', 'mountains', 'ground'):
            f = os.path.join(ROOT, n, step, 'region.pkl')
            if os.path.exists(f):
                try:
                    d = pickle.load(open(f, 'rb')); grid[n] = (d['GA'], d['GC']); break
                except Exception as e: grid[n] = None
    g = grid[n]
    if not g: return None
    GA, GC = g
    if not (0 <= y // 8 < len(GA) and 0 <= x // 8 < len(GA[0])): return False
    return bool(GA[y // 8][x // 8][0]) and (GC[y // 8][x // 8] & 7) not in (1, 2)

rows, fails = [], 0
for n, P in sorted(packs.items()):
    seen = set()
    for x, y, w, h, level, entry, *note in P.get('doors', []):
        key = (level, entry)
        if key in seen: continue   # the same pass's other touch boxes
        seen.add(key)
        boxes = [d for d in P['doors'] if d[4] == level and d[5] == entry]
        bx = min(d[0] for d in boxes); by = min(d[1] for d in boxes); ex = max(d[0] + d[2] for d in boxes); ey = max(d[1] + d[3] for d in boxes)
        t = region_for(level, entry)
        row = {'from': n, 'slot': P['slot'], 'door': [bx, by, ex - bx, ey - by], 'level': level, 'entry': entry, 'to': t, 'note': (note[0] if note else '')[:80]}
        why = []
        if t is None:
            row['kind'] = 'level'
            if level in (118, 119, 120): why.append('no region of slot %d takes entry %d' % (level, entry))
        else:
            row['kind'] = 'region'
            T = packs[t]
            arr = [a for a in T.get('arrivals', []) if a[2] == entry]
            al = [a for a in T.get('aliases', []) if a['slot'] == level]
            if not arr and not al and entry not in (0, 1, 2): why.append('%s has no arrival %d' % (t, entry))
            for a in arr: row['arrive'] = [a[0], a[1], a[3]]   # its ground is asserted walkable (both players) when pack.py builds the region
            back = [d for d in T.get('doors', []) if region_for(d[4], d[5]) == n]
            row['back'] = sorted({(d[4], d[5]) for d in back})
            if not back: row['oneway'] = True
        row['why'] = why; fails += bool(why); rows.append(row)

print('%-11s %-5s %-24s %-11s %-6s %-22s %s' % ('from', 'slot', 'door box', 'to', 'entry', 'arrival', 'result'))
for r in rows:
    res = 'FAIL ' + '; '.join(r['why']) if r['why'] else ('ok' + (' (one way)' if r.get('oneway') else '') + (' (walk: ' + r['walk'] + ')' if r.get('walk') else ''))
    print('%-11s %-5d %-24s %-11s %-6s %-22s %s' % (r['from'], r['slot'], ','.join(map(str, r['door'])), r['to'] or ('level %d' % r['level']), r['entry'], ','.join(map(str, r.get('arrive', []))), res))
print('doors', len(rows), 'between regions', sum(r['kind'] == 'region' for r in rows), 'fails', fails)
if OUT: json.dump(rows, open(OUT, 'w'), indent=1)
sys.exit(1 if fails else 0)
