#!/usr/bin/env python3
"""Where door-walk.js starts each walk (2026-12-23). Reads door-graph.py's --json list and adds, for every door:
  'start' [x, y]  a walkable spot near the door (the source region's nearest arrival, lined up with the door box)
  'key'           the arrow key that walks from there into the box
  'via'           the arrival entry door-walk.js travels into the source region with (that arrival's entry)
  python3 tools/test/door-plan.py DOORS.json OUT.json [WORKROOT]
"""
import json, os, sys, glob, pickle
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
src, out = sys.argv[1], sys.argv[2]
ROOT = sys.argv[3] if len(sys.argv) > 3 else 'C:/Users/jorda/lotrmod-work'
packs = {os.path.basename(f)[:-10]: json.load(open(f, encoding='utf-8')) for f in glob.glob(os.path.join(R, 'tools/region/*.pack.json'))}
grid = {}
def walk_ok(n, x, y):
    if n not in grid:
        grid[n] = None
        for step in ('forest', 'zonefit', 'mountains', 'ground'):
            f = os.path.join(ROOT, n, step, 'region.pkl')
            if os.path.exists(f):
                d = pickle.load(open(f, 'rb')); grid[n] = (d['GA'], d['GC']); break
    g = grid[n]
    if not g: return True   # no grid on this PC: trust the arrival
    GA, GC = g
    if not (0 <= y // 8 < len(GA) and 0 <= x // 8 < len(GA[0])): return False
    return bool(GA[y // 8][x // 8][0]) and (GC[y // 8][x // 8] & 7) not in (1, 2)
def path_ok(n, a, b):
    k = max(abs(b[0] - a[0]), abs(b[1] - a[1])) // 4 + 1
    return all(walk_ok(n, a[0] + (b[0] - a[0]) * i // k, a[1] + (b[1] - a[1]) * i // k) for i in range(k + 1))
rows = json.load(open(src))
# starts the grids here can't find (checked in play): (from, level, entry) -> start, key
FIXED = {('dunharrow', 108, 0): ([600, 470], 'ArrowUp')}   # the north pass, from the ground below its middle (the planner's pick stood in water)
for r in rows:
    n = r['from']; P = packs[n]; bx, by, bw, bh = r['door']; cx, cy = bx + bw // 2, by + bh // 2
    arr = sorted(P.get('arrivals', []), key=lambda a: abs(a[0] - cx) + abs(a[1] - cy))
    cands = []
    for a in arr[:3]:
        ax, ay = a[0], a[1]
        h0 = abs(ax - cx) - bw // 2 > abs(ay - cy) - bh // 2
        # a long thin box is walked into across its long side (a 840 x 40 pass is entered going up or down)
        ways = (True,) if bh >= 2 * bw else (False,) if bw >= 2 * bh else (h0, not h0)
        for horiz in ways:
            if horiz:   # walk left/right: line y up inside the box
                sy = min(max(ay, by + 8), by + bh - 8); sx = ax
                if bx <= sx <= bx + bw: continue
                key = 'ArrowLeft' if sx > cx else 'ArrowRight'; tgt = (cx, sy)
            else:
                sx = min(max(ax, bx + 8), bx + bw - 8); sy = ay
                if by <= sy <= by + bh: continue
                key = 'ArrowUp' if sy > cy else 'ArrowDown'; tgt = (sx, cy)
            if walk_ok(n, sx, sy):
                cands.append((0 if path_ok(n, (sx, sy), tgt) else 1, abs(sx - cx) + abs(sy - cy), [sx, sy], key, a[2]))
    if not cands:   # no arrival near (a one-way door): 48 px outside the box, on the side toward the region's middle
        sides = [(bx + bw + 48, cy, 'ArrowLeft'), (bx - 48, cy, 'ArrowRight'), (cx, by + bh + 48, 'ArrowUp'), (cx, by - 48, 'ArrowDown')]
        sides = sides[:2] if bh >= 2 * bw else sides[2:] if bw >= 2 * bh else sides
        for (sx, sy, key) in sides:
            if walk_ok(n, sx, sy): cands.append((0 if path_ok(n, (sx, sy), (cx, cy)) else 1, 999, [sx, sy], key, (arr[0][2] if arr else 0)))
        if not cands: cands = [(1, 999, [sx, sy], key, (arr[0][2] if arr else 0)) for (sx, sy, key) in sides[:1]]   # the grid here may be stale: try it anyway
    cands.sort(key=lambda c: (c[0], c[1]))
    if arr: r['arr'] = [arr[0][0], arr[0][1], arr[0][2]]   # the nearest arrival: door-walk.js's last walk is from there, diagonally
    if cands:
        c = cands[0]; r['start'], r['key'], r['via'], r['clear'] = c[2], c[3], c[4], c[0] == 0
    if (n, r['level'], r['entry']) in FIXED: r['start'], r['key'] = FIXED[(n, r['level'], r['entry'])]; r['clear'] = True
    print('%-10s -> %-10s start %-12s %-10s via %s %s' % (n, r['to'], r.get('start'), r.get('key'), r.get('via'), '' if r.get('clear') else 'PATH?'))
json.dump(rows, open(out, 'w'), indent=1)
