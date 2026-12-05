#!/usr/bin/env python3
"""Put a region's mountain layer into the page (v298, Helm's Deep, 2026-12-04).

    python3 tools/page/mountains.py MODULE_DIR MTN_DIR LEVEL V [--ambience] [--also L,L] [--out SITE_DIR]

MTN_DIR is a tools/region/mountains.py output (mountains.json, mountains.bin, mountains-rock.png,
mountains-ground.png). Sets the MTN_LAYERS entry for LEVEL (the region's slot) in the mountain layer module
(025-v255-isengard-s-mountains.js): its files (maps/x/M<LEVEL>data.wasm, M<LEVEL>r.png, M<LEVEL>g.png at ?v=V), atlas
sizes, ground palette rows and key colour. Isengard's entry (level 51) carries more (the drop, the flood, sound) and is
made by recomp/playroom/mountains-update.py; this tool leaves other levels' entries as they are. Without --ambience the
layer plays no sound of its own (the region's sound lives in its own module part). --out copies the files into
SITE_DIR/maps/x/.
"""
import json, os, re, shutil, sys
d, mdir, level, V = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4]
f = os.path.join(d, '025-v255-isengard-s-mountains.js')
src = open(f, encoding='utf-8', newline='').read()
info = json.load(open(os.path.join(mdir, 'mountains.json')))
cfg = dict(bin='maps/x/M%ddata.wasm?v=%s' % (level, V), rock='maps/x/M%dr.png?v=%s' % (level, V), ground='maps/x/M%dg.png?v=%s' % (level, V),
           nRock=info['rock'], nGround=info['ground'], rows=info['ground_rows'], key=info['key'], shade=info['shade'], level=level)
if '--ambience' not in sys.argv: cfg['ambience'] = False
if '--also' in sys.argv: cfg['also'] = [int(v) for v in sys.argv[sys.argv.index('--also') + 1].split(',')]   # other slots that load the region (Edoras)
if info.get('vents'): cfg['vents'] = info['vents']   # smoke / steam plumes (tools/region/stamps.py vents: Helm's Deep's burnt farms)
if info.get('water') and os.path.exists(os.path.join(mdir, 'water.png')):   # page-drawn water (Edoras' rivers): tools/region/water.py
    cfg['water'] = 'maps/x/M%dw.png?v=%s' % (level, V)
    if info.get('wtone'): cfg['wtone'] = info['wtone']
line = '    ' + json.dumps(cfg, separators=(',', ':')) + ','
a = src.index('  const MTN_LAYERS = [\n') + len('  const MTN_LAYERS = [\n'); b = src.index('  ];\n', a)
rows = src[a:b].split('\n')[:-1]
assert all(r.startswith('    {') and r.endswith('},') for r in rows), 'unexpected MTN_LAYERS lines'
lv = [int(re.search(r'"level":(\d+)', r).group(1)) for r in rows]
if level in lv: rows[lv.index(level)] = line
else: rows.append(line)
src = src[:a] + '\n'.join(rows) + '\n' + src[b:]
open(f, 'w', encoding='utf-8', newline='').write(src)
print('mountain layer', level, 'rock', info['rock'], 'ground', info['ground'], 'key', info['key'], 'layers', sorted(set(lv + [level])))
if '--out' in sys.argv:
    o = os.path.join(sys.argv[sys.argv.index('--out') + 1], 'maps', 'x'); os.makedirs(o, exist_ok=True)
    for a_, b_ in (('mountains.bin', 'M%ddata.wasm'), ('mountains-rock.png', 'M%dr.png'), ('mountains-ground.png', 'M%dg.png'), ('water.png', 'M%dw.png')):
        if a_ == 'water.png' and 'water' not in cfg: continue
        shutil.copy(os.path.join(mdir, a_), os.path.join(o, b_ % level))
