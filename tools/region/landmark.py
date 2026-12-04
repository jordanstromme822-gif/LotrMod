#!/usr/bin/env python3
"""A landmark layer for the Play Room (made general from tools/region/orthanc/layer.py, 2026-12-04): a tall building's
upper part drawn by the page over the game's picture, so heroes walk behind it, with the cast shadow on the ground.

    python3 tools/region/landmark.py REGION_DIR CONFIG.json OUT_DIR

CONFIG: {"name", "level": the region's level, "picture": RGBA PNG of the part above the map (tools/region/orthanc/
orthanc_top.png for Orthanc's horns), "block": index of the region block it stands on, "dx", "dy": the picture's top-left
from that block's corner (px), "ground_dy": from the picture's top to the building's top row in the map, "base_h": the
building's height in the map (its dark pixels make the rest of the shadow), "foot": its foot below that, "lean": the
shadow's run east and up per px of height, "fade": height at which the shadow has faded out, "dark": its strength}.
REGION_DIR: tools/region/region.py output (region.json, region.png).
OUT_DIR/layer.json: the picture, its spot, the shadow (PNG, grey = darkness) and its spot, and sample points of the
region's ground that the page matches against the game's picture to place the layer to the pixel.
"""
import base64, io, json, os, sys
import numpy as np
from PIL import Image
from scipy import ndimage
D, cfg_path, out = sys.argv[1:4]
C = json.load(open(cfg_path)); top_path = C['picture']
d = json.load(open(os.path.join(D, 'region.json')))
reg = np.asarray(Image.open(os.path.join(D, 'region.png')).convert('RGB'))
b = d['blocks'][C.get('block', 0)]
ox, oy = b['x'] * 32 + C['dx'], b['y'] * 32 + C['dy']      # the picture's top-left in level px
top = np.asarray(Image.open(top_path))
H, W = top.shape[:2]
# cast shadow (preview.py): the tower, base and top, laid down toward the east on the ground
BASEH = C.get('base_h', 330)   # the building's own height in the map below the picture
GROUND = C.get('ground_dy', 512)   # from the picture's top to the building's top row in the map
base = reg[oy + GROUND:oy + GROUND + BASEH, ox:ox + W].astype(np.float32)
sil = np.zeros((H + BASEH, W), bool); sil[:H] = top[..., 3] > 0; sil[H:] = base.mean(-1) < 70
x0, y0 = ox - 300, oy - 60; x1, y1 = ox + W + 700, oy + H + 360
sh = np.zeros((y1 - y0, x1 - x0), np.float32)
gy0 = oy + GROUND + C.get('foot', 300) - y0
ys, xs = np.nonzero(sil); hgt = (H + C.get('foot', 300)) - ys
LX, LY = C.get('lean', [0.85, 0.12])   # the shadow's run per px of height (east, up)
px = (ox - x0) + xs + (hgt * LX).astype(int); py = gy0 - (hgt * LY).astype(int)
ok = (px >= 0) & (px < sh.shape[1]) & (py >= 0) & (py < sh.shape[0])
sh[py[ok], px[ok]] = np.maximum(sh[py[ok], px[ok]], 1 - hgt[ok] / C.get('fade', 1600))
sh = ndimage.grey_dilation(sh, size=(3, 3)); sh = ndimage.uniform_filter(sh, 3)
a = np.clip(sh * C.get('dark', 0.42) * 255, 0, 255).astype(np.uint8)
yy, xx = np.nonzero(a > 2); sy0, sy1, sx0, sx1 = yy.min(), yy.max() + 1, xx.min(), xx.max() + 1
a = a[sy0:sy1, sx0:sx1]
def png(arr, mode):
    f = io.BytesIO(); Image.fromarray(arr, mode).save(f, 'PNG', optimize=True); return base64.b64encode(f.getvalue()).decode()
# matching samples: contrasty, non-blue ground pixels around the tower (not under the horns or the shadow)
g = reg.astype(np.int32)
R0, R1 = max(0, oy - 500), min(reg.shape[0], oy + H + 900); C0, C1 = max(0, ox - 700), min(reg.shape[1], ox + W + 700)
win = g[R0:R1, C0:C1]
lum = win.sum(-1)
edge = np.abs(np.diff(lum, axis=1, prepend=lum[:, :1])) + np.abs(np.diff(lum, axis=0, prepend=lum[:1]))
blue = win[..., 2] > win[..., 0] + 12
cover = np.zeros(lum.shape, bool)
cover[max(0, oy - R0):oy - R0 + H, max(0, ox - C0):ox - C0 + W] |= top[:min(H, R1 - oy), :min(W, C1 - ox), 3] > 0
sb = np.zeros(lum.shape, bool); sb[sy0 + y0 - R0:sy1 + y0 - R0, sx0 + x0 - C0:sx1 + x0 - C0] = a > 2
score = np.where(blue | cover | sb | (lum == 0), 0, edge)
rng = np.random.default_rng(1)
samples = []
for gy in range(0, score.shape[0], 20):            # the best spot in each 20 px square
    for gx in range(0, score.shape[1], 20):
        s = score[gy:gy + 20, gx:gx + 20]
        if s.size and s.max() > 60:
            k = np.argmax(s); yy_, xx_ = divmod(k, s.shape[1])
            p = win[gy + yy_, gx + xx_]
            samples.append([int(C0 + gx + xx_), int(R0 + gy + yy_), int(p[0]), int(p[1]), int(p[2])])
lay = dict(x=int(ox), y=int(oy), w=W, h=H, top=png(top, 'RGBA'), sx=int(x0 + sx0), sy=int(y0 + sy0), sw=int(a.shape[1]), sh=int(a.shape[0]),
           shadow=png(a, 'L'), samples=samples, level=C['level'], name=C.get('name', ''))
os.makedirs(out, exist_ok=True)
json.dump(lay, open(os.path.join(out, 'layer.json'), 'w'))
print('layer', ox, oy, W, H, 'shadow', lay['sx'], lay['sy'], a.shape, 'samples', len(samples), 'json', os.path.getsize(os.path.join(out, 'layer.json')))
