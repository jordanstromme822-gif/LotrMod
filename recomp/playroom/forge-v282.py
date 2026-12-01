"""Play Room v282: Isengard's forge yard (tools/region/stamps.py) on a page that loads the region from its own file (v280+).

python3 recomp/playroom/forge-v282.py IN.html PACK_DIR MTN_DIR OUT_DIR V

PACK_DIR: tools/region/pack.py output (region.bin, tables.bin); MTN_DIR: the stamped layer (mountains.bin, atlases,
mountains.json). Swaps the slot's level and object table entries, the region file (OUT_DIR/maps/x/R51data.wasm, its size
in the page and regions.js, ?v=V) and the mountain layer (current recomp/playroom/mountain-layer.js with the page's own
config, updated with the new atlases, ground rows and vents; OUT_DIR/maps/x/M51data.wasm, M51r.png, M51g.png at ?v=V).
The far valley and water pictures (M51p/M51f/M51w) stay as published.
"""
import json, os, re, shutil, struct, sys
src, pdir, mdir, odir, V = sys.argv[1:6]; V = int(V)
HERE = os.path.dirname(os.path.abspath(__file__))
html = open(src, encoding='utf-8').read()
os.makedirs(os.path.join(odir, 'maps', 'x'), exist_ok=True)
def once(a, b):
    global html
    assert html.count(a) == 1, (a[:80], html.count(a))
    html = html.replace(a, b)

# level and object table entries for the slot
data = open(os.path.join(pdir, 'region.bin'), 'rb').read(); tables = open(os.path.join(pdir, 'tables.bin'), 'rb').read()
assert json.load(open(os.path.join(pdir, 'region.json')))['base'] == 0x1C80000 and 0x1C80000 + len(data) <= 0x2000000
lv_at = struct.unpack('<I', tables[:4])[0]; lv = tables[4:4 + 0x4C]
ob_at = struct.unpack('<I', tables[0x50:0x54])[0]; ob = tables[0x54:0x60]
assert lv_at == 0x6A97C and ob_at == 0x6C354
for at, b in ((lv_at, lv), (ob_at, ob)):
    pat = r'g\.set\(hexBytes\("([0-9a-f]+)"\), 0x%X\);' % at
    assert len(re.findall(pat, html)) == 1, hex(at)
    html = re.sub(pat, 'g.set(hexBytes("%s"), 0x%X);' % (b.hex(), at), html)

# the region file and its size
old = int(re.search(r'const REGION = new Uint8Array\((\d+)\);', html).group(1))
once('const REGION = new Uint8Array(%d);' % old, 'const REGION = new Uint8Array(%d);' % len(data))
once('file: "maps/x/R51data.wasm?v=', 'file: "maps/x/R51data.wasm?v=')
html = re.sub(r'file: "maps/x/R51data\.wasm\?v=\d+", at: 0x1C80000, size: %d' % old,
              'file: "maps/x/R51data.wasm?v=%d", at: 0x1C80000, size: %d' % (V, len(data)), html, 1)
assert 'R51data.wasm?v=%d", at: 0x1C80000, size: %d' % (V, len(data)) in html
shutil.copy(os.path.join(pdir, 'region.bin'), os.path.join(odir, 'maps', 'x', 'R51data.wasm'))

# the mountain layer: current code, the page's config with the new data
a = html.index("  // v255 Isengard's mountains"); b = html.index("  // v247 Orthanc's four horns (tools/region/orthanc)")
m = re.search(r'const O = (\{.*?\});\n', html[a:b]); O = json.loads(m.group(1))
info = json.load(open(os.path.join(mdir, 'mountains.json')))
O.update(bin='maps/x/M51data.wasm?v=%d' % V, rock='maps/x/M51r.png?v=%d' % V, ground='maps/x/M51g.png?v=%d' % V,
         nRock=info['rock'], nGround=info['ground'], rows=info['ground_rows'], vents=info['vents'])
js = open(os.path.join(HERE, 'mountain-layer.js'), encoding='utf-8').read().replace('__MOUNTAINS__', json.dumps(O, separators=(',', ':')))
html = html[:a] + js + html[b:]
for f, g in (('mountains.bin', 'M51data.wasm'), ('mountains-rock.png', 'M51r.png'), ('mountains-ground.png', 'M51g.png')):
    shutil.copy(os.path.join(mdir, f), os.path.join(odir, 'maps', 'x', g))
open(os.path.join(odir, 'index.html'), 'w', encoding='utf-8').write(html)
print('ok', len(html), 'region', len(data), 'rock', info['rock'], 'ground', info['ground'], 'vents', len(info['vents']))
