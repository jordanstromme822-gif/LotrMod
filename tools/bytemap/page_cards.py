#!/usr/bin/env python3
"""Card checks, page side: report of the page's writes into game memory (Phase 1.5, 2026-12-03).

    python3 tools/bytemap/page_cards.py SITE_DIR DUMP.json [DUMP2.json ...] [--out report.json]

DUMP.json = the probe result of tools/test/region-walk.js run with PASSES=1 INJ=tools/bytemap/page-watch.js
PROBE=tools/bytemap/page-dump.js (one per test run: 1-player, 2-player, online...).

Each 64-byte card the page wrote gets:
  - page owners: the comment naming a version or tool on the writing line, else the nearest whole-line comment above
    (the same rule as rom-writes.js), or the page file for separate files (campfire.js, seamless.js ...)
  - hook names: RAM the mod's own GBA code (tools/*/*.c) names with #define at that card, so a page write into a hook's
    mailbox reads as such

Fails (exit 1) when the page writes somewhere that isn't game memory (engine heap) or into the ROM while the game runs,
or when two page features write the same card and page-allow.json doesn't list it with a reason.
"""
import json, os, re, sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
args = [a for a in sys.argv[1:] if not a.startswith('--')]
out_path = sys.argv[sys.argv.index('--out') + 1] if '--out' in sys.argv else None
if out_path in args: args.remove(out_path)
site, dumps = args[0], args[1:]

src = open(os.path.join(site, 'index.html'), encoding='utf8').read().split('\n')
NAME = re.compile(r'//.*?\b(v\d{2,3}[a-z]?\b[^.;]{0,80}|tools/[\w/.-]+)')
def owner(where):
    f, _, ln = where.rpartition(':')
    if where in ('test', '?'): return where
    if f != 'index.html': return f
    ln = int(ln); m = NAME.search(src[ln - 1] if ln <= len(src) else '')
    if m: return m.group(1).strip()
    for i in range(ln - 2, max(-1, ln - 400), -1):
        if re.match(r'\s*//', src[i]):
            m = NAME.search(src[i])
            if m: return m.group(1).strip()
    return 'line %d' % ln

# RAM the hooks name
claims = defaultdict(list)
DEF = re.compile(r'#define\s+(\w+)\s+\(?\*?\s*\(\s*volatile\s+\w+\s*\*+\s*\)\s*(0x0[23][0-9A-Fa-f]{6})')
for d, _, fs in os.walk(os.path.join(ROOT, 'tools')):
    for fn in fs:
        if not fn.endswith(('.c', '.h')): continue
        p = os.path.join(d, fn)
        for m in DEF.finditer(open(p, encoding='utf8', errors='replace').read()):
            a = int(m.group(2), 16)
            claims[a >> 6 << 6].append('%s (%s)' % (m.group(1), os.path.relpath(p, ROOT)))

cards = defaultdict(lambda: defaultdict(int))
for dp in dumps:
    d = json.load(open(dp))
    for k, sites in d['cards'].items():
        for s, n in sites.items(): cards[k][s] += n

allow = []
ap = os.path.join(HERE, 'page-allow.json')
if os.path.exists(ap):
    for a in json.load(open(ap))['allow']:
        x, y = (int(v, 16) for v in a['at'].split('-')); allow.append((x, y, a['why']))

rows, bad = [], []
for k in sorted(cards):
    reg, _, addr = k.partition(':'); addr = int(addr, 16)
    owners = sorted({owner(s) for s in cards[k] if s not in ('test', '?')})
    if not owners: continue
    kind = reg.split('.')[-1]
    row = {'card': k, 'owners': owners, 'sites': dict(cards[k]), 'hook_names': sorted(set(claims.get(addr, [])))[:6]}
    why = next((w for x, y, w in allow if x <= addr < y), None)
    if kind in ('heap', 'rom'): row['problem'] = 'page writes outside game RAM' if kind == 'heap' else 'page writes into the ROM while the game runs'
    elif len(owners) > 1 and not why: row['problem'] = 'two page features write this card'
    if why: row['allowed'] = why
    rows.append(row)
    if 'problem' in row and not why: bad.append(row)

for r in rows:
    flag = 'FAIL' if r in bad else ('ok* ' if 'allowed' in r else 'ok  ')
    print(flag, r['card'], '|', '; '.join(r['owners'])[:110], ('| hooks: ' + ', '.join(r['hook_names'])[:80]) if r['hook_names'] else '', ('| ' + r['problem']) if r in bad else '')
print('%d cards written by the page, %d problem(s)' % (len(rows), len(bad)))
if out_path: json.dump({'cards': rows, 'problems': len(bad)}, open(out_path, 'w'), indent=1)
sys.exit(1 if bad else 0)
