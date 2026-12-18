#!/usr/bin/env python3
"""Region storage ranges and the door graph (plan Phase 3b, v332).

Since v332 the page (recomp/page/src/043-regionsjs.html) keeps each region at its own byte range [base, base + size) in
the window 0x1C80000-0x2000000 instead of one of two halves. The rule: two regions joined by any door (a region's own
walked door, or a story door the game's levels keep) must have ranges that don't overlap, so the one the hero walks
into is put in without touching the one the game is in.

  python3 tools/region/banks.py                 # every region's range, its neighbours, any clash
  python3 tools/region/banks.py plan.json       # also place new regions: [{"name", "level", "size", "next": [levels]}]

Neighbours come from the Story map's exits (028 EE: every level's own doors, story doors included) and the regions'
walked doors (041 W3R doors); a level belongs to the region whose W3R entry lists it (W3R 'of').
A new region is given the lowest free range that clears all its neighbours (and the zone table room at the window's
start, 8 + 32 * 32 bytes).

v336, slot sharing: regions that load as the same level slot each list their arrival entries (043 'entries'); their
3D World entries name them ('region': the 043 name) and a door into one gives the arrival as a 4th number ([x, y, at,
entry]). Two regions of one slot must never be joined by a door (the page rewrites the slot's level records only while
the game loads another of them), and their entries must not repeat.
"""
import json, re, sys, os
ROOT = os.path.join(os.path.dirname(__file__), '..', '..')
SRC = os.path.join(ROOT, 'recomp', 'page', 'src')
WIN0, WIN1, TABLE = 0x1C80000, 0x2000000, 8 + 32 * 32

def js_obj(t):   # the page's small JS literals -> JSON
    t = re.sub(r'//[^\n]*', '', t)
    t = re.sub(r'([{,]\s*)([A-Za-z_]\w*)\s*:', r'\1"\2":', t)
    t = re.sub(r'([{,]\s*)(\d+)\s*:', r'\1"\2":', t)
    t = re.sub(r'0x([0-9A-Fa-f]+)', lambda m: str(int(m.group(1), 16)), t)
    t = re.sub(r',\s*([}\]])', r'\1', t)
    return json.loads(t)

def load():
    s43 = open(os.path.join(SRC, '043-regionsjs.html')).read()
    body = s43.split('const REGIONS = (window.__regionsTest || [')[1].split(']).map(')[0]
    regs = js_obj('[' + body + ']')
    for r in regs: r.setdefault('levels', [r['level']])
    s41 = open(os.path.join(SRC, '041-world3djs.html')).read()
    w = s41.split('const W3R = [')[1]
    depth, k = 1, 0
    while depth:
        depth += {'[': 1, ']': -1}.get(w[k], 0); k += 1
    w3r = js_obj('[' + w[:k - 1] + ']')
    s28 = open(os.path.join(SRC, '028-gbrhost.js')).read()
    ee = json.loads(re.search(r'const EE = (\{.*?\});', s28).group(1))
    return regs, w3r, ee

def shared_levels(regs):
    cnt = {}
    for r in regs:
        for l in r['levels']: cnt[l] = cnt.get(l, 0) + 1
    return {l for l, n in cnt.items() if n > 1}

def graph(regs, w3r, ee):
    region_of = {}   # level -> index in regs (a shared slot's levels: none, see by_entry)
    sh = shared_levels(regs)
    by_entry = {}    # (shared level, arrival entry) -> index
    for i, r in enumerate(regs):
        for l in r['levels']:
            if l in sh:
                for e in r.get('entries', []): by_entry[(l, e)] = i
    for i, r in enumerate(regs):
        if r.get('entries') and any(l in sh for l in r['levels']):
            w = next((x for x in w3r if x.get('region') == r['name']), None)
        else:
            w = next((x for x in w3r if not x.get('region') and any(int(l) in r['levels'] for l in x['of'])), None)
        lv = set(r['levels']) | ({int(l) for l in w['of']} | {w['at']} if w else set())
        r['all'] = sorted(lv); r['w3r'] = w
        for l in lv:
            if l not in sh: region_of.setdefault(l, i)
    nb = {i: {} for i in range(len(regs))}   # i -> {j: 'walk' or 'story'}
    def link(i, t, kind, entry=None):
        j = by_entry.get((t, entry)) if t in sh else region_of.get(t)
        if j is None or j == i: return
        for a, b in ((i, j), (j, i)):
            if nb[a].get(b) != 'walk': nb[a][b] = kind
    for i, r in enumerate(regs):
        # the game's own exits; exits to level 0 go to its story screens (chapter ends), not into the Anduin region
        for l in r['all']:
            if l in sh: continue   # a shared slot's game exits are its first region's (the Westfold's); a sharer's walked doors and screen (e.g. 218) say the rest
            for e in ee.get(str(l), []):
                if e[0] == 1 and e[3] != 0: link(i, e[3], 'story')
        for d in (r['w3r'] or {}).get('doors', []): link(i, d[2], 'walk', d[3] if len(d) > 3 else None)
    return region_of, nb

def check_shared(regs, nb):
    """regions sharing a slot: distinct entries, no door between them, a door into the slot names an entry"""
    bad = 0; sh = shared_levels(regs)
    for l in sorted(sh):
        idx = [i for i, r in enumerate(regs) if l in r['levels']]
        seen = {}
        for i in idx:
            r = regs[i]
            if not r.get('entries'): print('  slot %d: %s lists no arrival entries' % (l, r['name'])); bad += 1
            if not r.get('tab'): print('  slot %d: %s has no slot records (tab)' % (l, r['name'])); bad += 1
            for e in r.get('entries', []):
                if e in seen: print('  slot %d: entry %d is both %s and %s' % (l, e, seen[e], r['name'])); bad += 1
                seen[e] = r['name']
            for j in idx:
                if j != i and j in nb[i]: print('  slot %d: %s and %s share it and are joined by a door' % (l, r['name'], regs[j]['name'])); bad += 1
        print('slot %d shared by %s' % (l, ', '.join('%s %s' % (regs[i]['name'], regs[i].get('entries')) for i in idx)))
    return bad

def rng(r): return (r['at'], r['at'] + r['size'])
def clash(a, b): return a[0] < b[1] and b[0] < a[1]

def place(size, taken):
    """lowest start (4 KB steps) whose range clears every taken range and the zone table room"""
    cands = sorted({WIN0 + TABLE} | {(e + 0xFFF) & ~0xFFF for _, e in taken})
    for s in cands:
        if s < WIN0 + TABLE: continue
        if s + size <= WIN1 and not any(clash((s, s + size), t) for t in taken): return s
    return None

def main():
    regs, w3r, ee = load()
    region_of, nb = graph(regs, w3r, ee)
    bad = check_shared(regs, nb); warn = 0
    for i, r in enumerate(regs):
        a, b = rng(r)
        names = sorted(regs[j]['name'] + ('' if k == 'walk' else '*') for j, k in nb[i].items())
        clashes = [(regs[j]['name'], k) for j, k in nb[i].items() if clash(rng(r), rng(regs[j]))]
        bad += sum(k == 'walk' for _, k in clashes); warn += sum(k == 'story' for _, k in clashes)
        print('%-18s %.2f-%.2f MB  next: %s%s' % (r['name'], (a - WIN0) / 2**20, (b - WIN0) / 2**20, ', '.join(names),
              ('  OVERLAP: ' + ', '.join(n + ('' if k == 'walk' else ' (story door)') for n, k in clashes)) if clashes else ''))
    print('(* = joined only by a story door the game\'s level keeps, if the region build kept it)')
    if len(sys.argv) > 1:
        plan = json.load(open(sys.argv[1]))
        print('\nnew regions:')
        for p in plan:
            taken = []
            for l in p['next']:
                if l in region_of: taken.append(rng(regs[region_of[l]]))
                else:
                    q = next((x for x in plan if x['level'] == l and 'at' in x), None)
                    if q: taken.append((q['at'], q['at'] + q['size']))
            s = place(p['size'], taken)
            if s is None: print('  %-16s NO ROOM for %.2f MB' % (p['name'], p['size'] / 2**20)); bad += 1; continue
            p['at'] = s
            # the biggest it could be at that start
            top = min([t[0] for t in taken if t[0] >= s] + [WIN1])
            print('  %-16s %.2f-%.2f MB (room up to %.2f MB there)  base 0x%X' % (p['name'], (s - WIN0) / 2**20,
                  (s + p['size'] - WIN0) / 2**20, (top - s) / 2**20, s))
    print('\nwalked-door overlaps (must be 0): %d; story-door overlaps (swap during the door\'s fade, check in play): %d' % (bad, warn // 2))
    return 1 if bad else 0

if __name__ == '__main__': sys.exit(main())
