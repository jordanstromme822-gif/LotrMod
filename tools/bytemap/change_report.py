#!/usr/bin/env python3
"""Change report for an update (Phase 1.5, 2026-12-03): what the new Play Room changes compared with the live one.

    python3 tools/bytemap/change_report.py LIVE_SITE NEW_SITE LIVE_BM.json NEW_BM.json [--out report.md]

LIVE_BM.json / NEW_BM.json come from tools/bytemap/rom-writes.js on each site (it hashes every 4 KB page of the built ROM).
The report lists:
  1. files added, removed or changed in the site (page, engine parts, maps/x region data ...)
  2. page changes: changed lines of index.html grouped by the feature comment they sit under (the byte map's owner rule)
  3. ROM: every 4 KB page of the built game that differs, grouped into runs, with the features that write there
     (new owners first, then the live ones), and ROM patches that appeared or went away
Nothing here judges the update: it is the list to read (and to test) before a publish.
"""
import difflib, hashlib, json, os, re, sys

args = [a for a in sys.argv[1:] if not a.startswith('--')]
out_path = sys.argv[sys.argv.index('--out') + 1] if '--out' in sys.argv else None
if out_path in args: args.remove(out_path)
live, new, lbm, nbm = args
L = []
say = L.append

def files(d):
    r = {}
    for root, _, fs in os.walk(d):
        for f in fs:
            p = os.path.join(root, f); r[os.path.relpath(p, d)] = hashlib.sha256(open(p, 'rb').read()).hexdigest()[:16]
    return r
fl, fn = files(live), files(new)
added = sorted(set(fn) - set(fl)); gone = sorted(set(fl) - set(fn)); changed = sorted(k for k in fn if k in fl and fn[k] != fl[k])
say('# Change report\n')
say('Live: %s  ->  new: %s\n' % (live, new))
say('## 1. Site files')
for k in added: say('- added   %s (%d bytes)' % (k, os.path.getsize(os.path.join(new, k))))
for k in gone: say('- removed %s' % k)
for k in changed: say('- changed %s (%d -> %d bytes)' % (k, os.path.getsize(os.path.join(live, k)), os.path.getsize(os.path.join(new, k))))
if not (added or gone or changed): say('- none')

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from owners import owner

say('\n## 2. Page (index.html)')
a = open(os.path.join(live, 'index.html'), encoding='utf8').read().split('\n')
b = open(os.path.join(new, 'index.html'), encoding='utf8').read().split('\n')
groups = {}
for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
    if tag == 'equal': continue
    key = owner(b, j1) if j2 > j1 else owner(a, i1)
    g = groups.setdefault(key, [0, 0, []]); g[0] += i2 - i1; g[1] += j2 - j1; g[2].append(j1 + 1)
for k, (rm, ad, at) in sorted(groups.items(), key=lambda kv: kv[1][2][0]):
    say('- %s: -%d +%d lines (new lines %s)' % (k, rm, ad, ', '.join(map(str, at[:6])) + (' ...' if len(at) > 6 else '')))
if not groups: say('- no changes')

say('\n## 3. Built ROM')
P, Q = json.load(open(lbm)), json.load(open(nbm))
pl, pn = P.get('pages', []), Q.get('pages', [])
diff = [i for i in range(max(len(pl), len(pn))) if (pl[i] if i < len(pl) else None) != (pn[i] if i < len(pn) else None)]
def ranges_of(bm):
    return [(int(r['start'], 16), int(r['end'], 16), r['owner']) for r in bm['ranges']]
rn, rl = ranges_of(Q), ranges_of(P)
runs = []
for i in diff:
    if runs and runs[-1][1] == i: runs[-1][1] = i + 1
    else: runs.append([i, i + 1])
say('%d of %d 4 KB pages differ (size %s -> %s)' % (len(diff), max(len(pl), len(pn)), hex(P.get('size', 0)), hex(Q.get('size', 0))))
for s, e in runs:
    x, y = s * 4096, e * 4096
    on = sorted({o for a0, a1, o in rn if a0 < y and a1 > x}); ol = sorted({o for a0, a1, o in rl if a0 < y and a1 > x})
    who = on or ol or ['(no recorded writer: the base patch or the game itself)']
    say('- 0x%07x-0x%07x (%d KB): %s' % (x, y, (y - x) // 1024, '; '.join(w[:70] for w in who[:4]) + (' ...' if len(who) > 4 else '')))
ko = {o for _, _, o in rl}; kn = {o for _, _, o in rn}
for o in sorted(kn - ko): say('- new ROM patch owner: %s' % o)
for o in sorted(ko - kn): say('- ROM patch owner gone: %s' % o)
say('\nOverlaps: live %d group(s), new %d group(s)' % (len(P['overlaps']), len(Q['overlaps'])))

text = '\n'.join(L)
print(text)
if out_path: open(out_path, 'w').write(text + '\n')
