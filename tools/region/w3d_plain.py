"""3D World picture of a region with no landmark layers (Fangorn, 2026-12-04): the whole region rendered from its
region.pkl, the land past its outline (never on screen in play) filled with a patch of its own edge (the deep wood), and
scaled to 3000 px on its longest side (a wood is all fine detail: 3 MB, not 9).

python3 tools/region/w3d_plain.py ROM REGION_DIR LEVELS PATCH_X,PATCH_Y OUT.webp

PATCH_X,PATCH_Y: region px of a 384 px square of the region to fill with (all land, none of it walkable).
"""
import os, pickle, subprocess, sys, tempfile
import numpy as np
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
rom, rdir, lvs, patch, out = sys.argv[1:6]
tmp = os.path.join(tempfile.mkdtemp(), 'full.png')
subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'render.py'), rom, rdir, lvs, tmp], check=True)
im = np.array(Image.open(tmp).convert('RGB'))
void = (im[..., 0] == 20) & (im[..., 1] == 24) & (im[..., 2] == 20)       # render.py's backdrop colour
R = pickle.load(open(os.path.join(rdir, 'region.pkl'), 'rb'))
for b in R['blocks']: void[b['y'] * 32:(b['y'] + b['h']) * 32, b['x'] * 32:(b['x'] + b['w']) * 32] = False   # the levels' own pits stay
x0, y0 = map(int, patch.split(',')); S = 384; P = im[y0:y0 + S, x0:x0 + S]
assert not void[y0:y0 + S, x0:x0 + S].any(), 'patch is not all land'
rng = np.random.default_rng(3); H, W = void.shape
for ty in range(0, H, S):
    for tx in range(0, W, S):
        m = void[ty:ty + S, tx:tx + S]
        if not m.any(): continue
        q = P[:, ::-1] if rng.random() < .5 else P
        im[ty:ty + m.shape[0], tx:tx + m.shape[1]][m] = q[:m.shape[0], :m.shape[1]][m]
o = Image.fromarray(im); k = 3000 / max(o.size)
o = o.resize((round(o.width * k), round(o.height * k)), Image.LANCZOS); o.save(out, 'WEBP', quality=72, method=6)
print(out, o.size)
