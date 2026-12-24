#!/usr/bin/env python3
"""Put a region's mountain layer into the page (v298, Helm's Deep, 2026-12-04).

    python3 tools/page/mountains.py MODULE_DIR MTN_DIR LEVEL V [--ambience] [--also L,L] [--region NAME --file TAG] [--out SITE_DIR]

MTN_DIR is a tools/region/mountains.py output (mountains.json, mountains.bin, mountains-rock.png,
mountains-ground.png). Sets the MTN_LAYERS entry for LEVEL (the region's slot) in the mountain layer module
(025-v255-isengard-s-mountains.js): its files (maps/x/M<LEVEL>data.wasm, M<LEVEL>r.png, M<LEVEL>g.png at ?v=V), atlas
sizes, ground palette rows and key colour. Isengard's entry (level 51) carries more (the drop, the flood, sound) and is
made by recomp/playroom/mountains-update.py; this tool leaves other levels' entries as they are. Without --ambience the
layer plays no sound of its own (the region's sound lives in its own module part). --out copies the files into
SITE_DIR/maps/x/.
v336, slot sharing: --region NAME (a 043 region of a shared slot) makes the layer draw only while that region is
picked; --file TAG names its files M<TAG>... in place of M<LEVEL>... (the Druadan road: --region Druadan --file 118d).
An entry is found again by its level and region.
"""
import json, os, re, shutil, sys
d, mdir, level, V = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4]
REGION = sys.argv[sys.argv.index('--region') + 1] if '--region' in sys.argv else None
TAG = sys.argv[sys.argv.index('--file') + 1] if '--file' in sys.argv else str(level)
f = os.path.join(d, '025-v255-isengard-s-mountains.js')
src = open(f, encoding='utf-8', newline='').read()
info = json.load(open(os.path.join(mdir, 'mountains.json')))
cfg = dict(region=REGION) if REGION else {}
cfg.update(bin='maps/x/M%sdata.wasm?v=%s' % (TAG, V), rock='maps/x/M%sr.png?v=%s' % (TAG, V), ground='maps/x/M%sg.png?v=%s' % (TAG, V),
           nRock=info['rock'], nGround=info['ground'], rows=info['ground_rows'], key=info['key'], shade=info['shade'], level=level)
if '--ambience' not in sys.argv: cfg['ambience'] = False
if '--also' in sys.argv: cfg['also'] = [int(v) for v in sys.argv[sys.argv.index('--also') + 1].split(',')]   # other slots that load the region (Edoras)
if info.get('vents'): cfg['vents'] = info['vents']   # smoke / steam plumes (tools/region/stamps.py vents: Helm's Deep's burnt farms)
if info.get('water') and os.path.exists(os.path.join(mdir, 'water.png')):   # page-drawn water (Edoras' rivers): tools/region/water.py
    cfg['water'] = 'maps/x/M%sw.png?v=%s' % (TAG, V)
    if info.get('wtone'): cfg['wtone'] = info['wtone']
line = '    ' + json.dumps(cfg, separators=(',', ':')) + ','
a = src.index('  const MTN_LAYERS = [\n') + len('  const MTN_LAYERS = [\n'); b = src.index('  ];\n', a)
rows = src[a:b].split('\n')[:-1]
assert all(r.startswith('    {') and r.endswith('},') for r in rows), 'unexpected MTN_LAYERS lines'
key = lambda r: (int(re.search(r'"level":(\d+)', r).group(1)), (re.search(r'"region":"([^"]*)"', r) or [None, None])[1])
lv = [key(r)[0] for r in rows]; ks = [key(r) for r in rows]
if (level, REGION) in ks: rows[ks.index((level, REGION))] = line
else: rows.append(line)
src = src[:a] + '\n'.join(rows) + '\n' + src[b:]
open(f, 'w', encoding='utf-8', newline='').write(src)
print('mountain layer', level, 'rock', info['rock'], 'ground', info['ground'], 'key', info['key'], 'layers', sorted(set(lv + [level])))
if '--out' in sys.argv:
    o = os.path.join(sys.argv[sys.argv.index('--out') + 1], 'maps', 'x'); os.makedirs(o, exist_ok=True)
    for a_, b_ in (('mountains.bin', 'M%ddata.wasm'), ('mountains-rock.png', 'M%dr.png'), ('mountains-ground.png', 'M%dg.png'), ('water.png', 'M%dw.png')):
        if a_ == 'water.png' and 'water' not in cfg: continue
        shutil.copy(os.path.join(mdir, a_), os.path.join(o, b_.replace('%d', '%s') % TAG))
