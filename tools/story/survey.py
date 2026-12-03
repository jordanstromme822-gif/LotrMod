#!/usr/bin/env python3
"""Story-script survey (Phase 1.5, 2026-12-03): what every level holds that the story depends on, read from the ROM.

    python3 tools/story/survey.py ROM PAGE_MODULE_DIR OUT_DIR

ROM = the original game (the level data the story runs on). PAGE_MODULE_DIR = recomp/page/src (level names, regions,
each hero's chapter order and the boss/side-quest marks come from the Story map module). Writes OUT_DIR/survey.json and
OUT_DIR/survey.md: per level its entry points, doors (and where they lead), story slide chains, the level's
object records by type (enemies, items, artifacts, vendors, triggers...), and the size of its script section, so a
joined level can be checked for every record that the story needs.

Level object data (docs/findings.md): table 0x0806C0F0, 12 bytes per level, +4 = blob: u16 sub-table offset, u16 entry
count, 8-byte entry points, then the sub table (part count, ...; +0xC + 8i = part offsets). Each part: u16 paths, scripts,
count, tail offsets, then record groups (tools/siege/spawns.py) of records [0] type, [4] x, [6] y. Story slides: table
0x0806F68C, 0x2C bytes each, +0x24 level, +0x25 type (4 first, 5 middle, 6 last), +0x26 next slide.
"""
import json, os, re, struct, sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'siege'))
from romlib import Rom, OBJECTS  # noqa: E402
from spawns import parse_groups  # noqa: E402

rom_path, page_dir, out = sys.argv[1:4]
R = Rom(rom_path)
rom = R.rom

# names and story order from the page's Story map module
sm = next(open(os.path.join(page_dir, f), encoding='utf8').read() for f in sorted(os.listdir(page_dir)) if 'const NAMES = [' in open(os.path.join(page_dir, f), encoding='utf8').read())
NAMES = json.loads(re.search(r'const NAMES = (\[.*?\]);', sm).group(1))
REG = json.loads(re.search(r'const REG = (\[.*?\]\]);', sm).group(1))
BOSS = {int(k): v for k, v in re.findall(r'(\d+): "([^"]+)"', re.search(r'const BOSS = \{(.*?)\};', sm).group(1))}
SIDE = {int(k) for k in re.findall(r'(\d+): 1', re.search(r'const SIDE = \{(.*?)\};', sm).group(1))}
HEROES = [(m.group(1), json.loads(m.group(2))) for m in re.finditer(r'\{ name: "([^"]+)", sub: "[^"]*", m: (\[\[.*?\]\]) \}', sm)]
def region(l): return next((r[2] for r in REG if r[0] <= l <= r[1]), '')

# what the record types are (docs/findings.md and the tools that place them); unknown types are listed by number
TYPES = {0x03: 'door/exit', 0x08: 'ladder/marker', 0x0A: 'ground item', 0x0B: 'enemy', 0x0E: 'enemy', 0x11: 'vendor',
         0x12: 'marker', 0x13: 'torch', 0x16: 'enemy', 0x19: 'enemy', 0x1A: 'orc spawn', 0x1B: 'breakable'}
ARTIFACT = 13   # ground item kinds 0-12 are the Artifacts (one save bit each), 13 = A Gem

# story slides: which slide chain starts which level
SLIDES = 0x0806F68C
slides = []
for i in range(0x50):
    s = rom[SLIDES - 0x08000000 + 0x2C * i:][:0x2C]
    slides.append(dict(i=i, level=s[0x24], type=s[0x25], next=s[0x26]))
# chains: first slide (type 4, or the single mid-level slides 0x14/0x19) to its last (type 6). The +0x24 byte of the last
# slide is the setState2 mode, not a level number: the level comes from story progress in RAM ([0x030041BC]) at run time
chains = []
for s in slides:
    if s['type'] != 4 or s['i'] > 0x39: continue
    k, seen = s['i'], []
    while k < len(slides) and k not in seen:
        seen.append(k)
        if slides[k]['type'] == 6 or k in (0x14, 0x19): break
        k = slides[k]['next']
    chains.append(dict(first=s['i'], slides=seen, mode=slides[seen[-1]]['level']))

def parts_of(L):
    blob = struct.unpack('<3I', rom[OBJECTS - 0x08000000 + 12 * L:][:12])[1]
    if not 0x08000000 <= blob < 0x08000000 + len(rom): return None
    b = rom[blob - 0x08000000:]; sub, n = struct.unpack('<HH', b[:4])
    ents = [struct.unpack('<HHBBBB', b[4 + 8 * i:12 + 8 * i]) for i in range(n)]
    np_ = b[sub]
    parts = []
    for i in range(np_):
        off = struct.unpack('<H', b[sub + 0xC + 8 * i:][:2])[0]
        try: parts.append(bytes(R.decomp(blob + off)))
        except Exception as e: parts.append(None)
    return blob, ents, parts

levels = []
for L in range(len(NAMES)):
    p = parts_of(L)
    row = dict(level=L, name=NAMES[L], region=region(L), boss=BOSS.get(L), side=L in SIDE)
    if not p: row['error'] = 'no object data'; levels.append(row); continue
    blob, ents, parts = p
    row['blob'] = hex(blob); row['entries'] = [dict(x=e[0], y=e[1], b=list(e[2:])) for e in ents]
    seen_parts = set()
    types, doors, items, vendors, scripts = Counter(), [], [], [], []
    for k, d in enumerate(parts):
        if d is None or len(d) < 8:
            continue
        op, osc, cnt, ot = struct.unpack('<HHHH', d[:8])
        if k == 0:
            row['part0_bytes'] = len(d); continue   # part 0: level-wide settings, not record groups
        if d in seen_parts:
            row.setdefault('same_parts', []).append(k); continue   # a part that repeats an earlier one (counted once)
        seen_parts.add(d)
        try: groups = parse_groups(d[8:])
        except Exception: row.setdefault('bad_parts', []).append(k); continue
        scripts.append(max(0, ot - osc))
        here = Counter()
        for g in groups:
            for it in g['items']:
                if len(it) < 8: continue
                t = it[0]; x, y = struct.unpack('<HH', it[4:8]); here[t] += 1
                if t == 0x03 and len(it) > 0xB: doors.append(dict(part=k, x=x, y=y, to=it[0xB]))
                elif t == 0x0A and len(it) > 8: items.append(dict(part=k, x=x, y=y, kind=it[8], artifact=it[8] < ARTIFACT))
                elif t == 0x11 and len(it) > 8: vendors.append(dict(part=k, x=x, y=y, kind=it[8]))
        for t, n in here.items(): types[t] = max(types[t], n)   # parts of one level are variants of the same rooms
    row['records'] = {('%02x %s' % (t, TYPES.get(t, '?'))): n for t, n in sorted(types.items())}
    def uniq(xs): return [dict(t) for t in dict.fromkeys(tuple((k, v) for k, v in x.items() if k != 'part') for x in xs)]
    doors, items, vendors = uniq(doors), uniq(items), uniq(vendors)
    row['parts'] = len(parts)
    row['doors'] = doors; row['items'] = items; row['vendors'] = vendors
    row['script_bytes'] = scripts
    levels.append(row)

os.makedirs(out, exist_ok=True)
json.dump(dict(levels=levels, heroes=[dict(name=n, chapters=m) for n, m in HEROES], slides=slides, chains=chains), open(os.path.join(out, 'survey.json'), 'w'), indent=1)

def row_parts(r): return r.get('parts', 0)
def nm(l): return '%d %s' % (l, NAMES[l] if l < len(NAMES) else '?')
md = ['# Story-script survey (original ROM)', '',
      'Generated by `tools/story/survey.py`. Per level: its entry points, its doors and where '
      'they lead, the records the story needs (Artifacts, vendors, bosses), all record types, and the size of its script '
      'section. Joining levels must keep every door, Artifact, vendor and script that the chapter order below runs through.', '']
md.append('## Chapter order per hero (from the Story map)\n')
for n, m in HEROES:
    md.append('- **%s**: ' % n + ' | '.join(' > '.join(nm(l) for l in ch) for ch in m))
md.append('')
md.append('## Story slide chains\n')
md.append('Each chain runs from its first slide to its last; the level it starts is not in the slide table (the last slide '
          'only gives the setState2 mode), it comes from story progress at run time. Chains: ' +
          '; '.join('0x%02X-0x%02X (%d)' % (c['first'], c['slides'][-1], len(c['slides'])) for c in chains) + '\n')
md.append('## Levels\n')
for r in levels:
    head = '### %s (%s)%s%s' % (nm(r['level']), r['region'] or '-', ' · boss: ' + r['boss'] if r.get('boss') else '', ' · side quest' if r.get('side') else '')
    md.append(head)
    if 'error' in r: md.append('- ' + r['error'] + '\n'); continue
    if r.get('same_parts'): md.append('- parts %s repeat an earlier part (counted once)' % r['same_parts'])
    md.append('- entry points: %d' % len(r['entries']))
    if r['doors']: md.append('- doors: ' + '; '.join('to %s at (%d,%d)' % (nm(d['to']), d['x'], d['y']) for d in r['doors']))
    arts = [i for i in r['items'] if i['artifact']]
    if arts: md.append('- Artifacts: ' + '; '.join('kind %d at (%d,%d)' % (i['kind'], i['x'], i['y']) for i in arts))
    other = [i for i in r['items'] if not i['artifact']]
    if other: md.append('- other ground items: %d' % len(other))
    if r['vendors']: md.append('- vendors: ' + '; '.join(('forge' if v['kind'] == 0 else 'spirit shrine' if v['kind'] == 2 else 'kind %d' % v['kind']) + ' at (%d,%d)' % (v['x'], v['y']) for v in r['vendors']))
    if row_parts(r) > 2: md.append('- %d record parts (variants of the same rooms; records counted once, the most any part has)' % (r['parts'] - 1))
    md.append('- records: ' + ', '.join('%s x%d' % kv for kv in r['records'].items()))
    if any(r['script_bytes']): md.append('- script section bytes per part: %s' % r['script_bytes'])
    md.append('')
open(os.path.join(out, 'survey.md'), 'w').write('\n'.join(md) + '\n')
print(len(levels), 'levels ->', out)
