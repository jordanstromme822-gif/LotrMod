#!/usr/bin/env python3
"""Orthanc's window bands (Phase 4 item 1, design point 5; 2026-12-23): one band of windows per floor on the Orthanc
landmark layer (recomp/page/src/026, 656 x 576 px), bottom to top: Tower Levels' four rooms, then the hall.

    python3 tools/region/orthanc_windows.py ROM REGION_DIR LANDMARK_TOP.png OUT_DIR

Game art only: each band's windows are cut, unscaled and unmirrored, from that floor's own south wall in the interior
region's ground (tools/region/orthanc_in_gen.py's region.pkl drawn with the game's tiles), each window used once, left to
right as they stand in the wall. On the tower they go one per horn at the band's height, centred on the horn, only where
the horn is wider than the window with 3 px to spare on each side.
Floors (interior region px, layout b): room 1 x 0-544 (the Tower Door arrival, entry 0), room 2 544-1088, room 3
1088-1632, room 4 1632-2240 (the door up), joined by the stairs at 53, 947 and 1154; the hall above (y < 768).
Writes OUT_DIR/windows.json (per band: the floor's region rectangle, which the page tests the heroes' positions
against, and each window's place on the layer and in the region), OUT_DIR/band-N.png (layer-sized, transparent, the
band's windows) and OUT_DIR/check.png (the layer with every band, beside the walls they came from, both at 2x).
"""
import json, os, subprocess, sys
import numpy as np
from PIL import Image
from scipy import ndimage

rom, rdir, top_png, out = sys.argv[1:5]
HERE = os.path.dirname(os.path.abspath(__file__))
os.makedirs(out, exist_ok=True)
ground = os.path.join(out, 'ground.png')
subprocess.run([sys.executable, os.path.join(HERE, 'render.py'), rom, rdir, '53,57', ground], check=True, stdout=subprocess.DEVNULL)
G = np.array(Image.open(ground).convert('RGB'))
gi = G.astype(int); r, g, b = gi[..., 0], gi[..., 1], gi[..., 2]
glass = ((b - g > 40) & (b > 110)) | ((r - g > 60) & (b - g > 30))     # the blue and the rose panes
lab, _ = ndimage.label(ndimage.binary_closing(glass, np.ones((3, 3))))
wins = [(s[1].start, s[0].start, s[1].stop - s[1].start, s[0].stop - s[0].start) for s in ndimage.find_objects(lab)]
wins = [w for w in wins if w[3] >= 20 and 6 <= w[2] <= 30]

# the floors, bottom to top: each one's rectangle and the y range of its south wall's window row
FLOORS = [('Tower Levels room 1', (0, 768, 544, 1248), (1170, 1248)), ('Tower Levels room 2', (544, 768, 1088, 1248), (1170, 1248)),
          ('Tower Levels room 3', (1088, 768, 1632, 1248), (1170, 1248)), ('Tower Levels room 4', (1632, 768, 2240, 1248), (1170, 1248)),
          ('Orthanc hall', (0, 0, 1248, 768), (640, 768))]
BAND_Y = [470, 390, 310, 230, 165]          # the window tops on the layer, bottom band first

T = Image.open(top_png).convert('RGBA'); A = np.array(T)[..., 3] > 0
def horns(y, h):
    """the horns' spans (x0, x1) on the layer between rows y and y + h (all rows solid)"""
    solid = A[y:y + h].all(0); spans, x = [], 0
    while x < len(solid):
        if solid[x]:
            x0 = x
            while x < len(solid) and solid[x]: x += 1
            spans.append((x0, x))
        else: x += 1
    return spans

bands, used = [], set()
for n, ((name, rect, (wy0, wy1)), by) in enumerate(zip(FLOORS, BAND_Y)):
    src = sorted([w for w in wins if rect[0] <= w[0] < rect[2] and wy0 <= w[1] < wy1], key=lambda w: w[0])
    layer = Image.new('RGBA', T.size, (0, 0, 0, 0)); placed = []
    hmax = max(w[3] for w in src)
    for (x0, x1) in horns(by, hmax):
        if not src: break
        w = src[0]
        if x1 - x0 < w[2] + 6: continue
        src.pop(0); assert w not in used; used.add(w)
        lx = (x0 + x1 - w[2]) // 2
        layer.paste(Image.fromarray(G[w[1]:w[1] + w[3], w[0]:w[0] + w[2]]), (lx, by))
        placed.append(dict(layer=[lx, by, w[2], w[3]], region=list(w[:2])))
    assert placed, ('no horn wide enough', name, by)
    layer.save(os.path.join(out, 'band-%d.png' % n))
    bands.append(dict(floor=name, region_rect=list(rect), windows=placed))
    print(n, name, 'windows', len(placed), 'left in its wall', len(src))
json.dump(dict(layer=dict(x=5408, y=9696, w=T.size[0], h=T.size[1]), bands=bands), open(os.path.join(out, 'windows.json'), 'w'), indent=1)

# check: the layer with every band (on the grass green the page shows it over), beside the walls the windows came from
lit = Image.new('RGBA', T.size, (40, 90, 40, 255)); lit.alpha_composite(T)
for n in range(len(bands)): lit.alpha_composite(Image.open(os.path.join(out, 'band-%d.png' % n)))
walls = [Image.fromarray(G[wy0 - 8:wy1, rect[0]:rect[2]]) for _, rect, (wy0, wy1) in FLOORS]
W = max(lit.width, max(w.width for w in walls)); H = lit.height + sum(w.height + 6 for w in walls)
chk = Image.new('RGB', (lit.width + 12 + max(w.width for w in walls), max(lit.height, sum(w.height + 6 for w in walls))), (16, 16, 16))
chk.paste(lit.convert('RGB'), (0, 0)); y = 0
for w in reversed(walls): chk.paste(w, (lit.width + 12, y)); y += w.height + 6
chk.resize((chk.width * 2, chk.height * 2), Image.NEAREST).save(os.path.join(out, 'check.png'))
print('wrote', out)
