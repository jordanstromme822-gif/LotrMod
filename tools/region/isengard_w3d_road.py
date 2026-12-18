#!/usr/bin/env python3
"""Isengard's 3D World picture with the Westfold road (v333, 2026-12-17): the published maps/x/R51.webp keeps its far plain,
water and landmark art (not in the recipe), so only the new road is laid over it.

    python3 tools/region/isengard_w3d_road.py ROM WORK/dam/region.pkl LIVE_R51.webp OUT.webp
"""
import pickle, subprocess, sys, os
import numpy as np
from PIL import Image
from scipy import ndimage
Image.MAX_IMAGE_PIXELS = None
rom, pk, live, out = sys.argv[1:5]
R = pickle.load(open(pk, 'rb'))
road = np.asarray(R['road'])
x0, y0, x1, y1 = 4150, 15050, 5100, 16000
NX = 4340   # only the new road: the south road (x < 4340 here) stays as published
box = np.zeros_like(road); box[y0 // 8:y1 // 8, x0 // 8:x1 // 8] = True
nb = box.copy(); nb[:, :NX // 8] = False
m = ndimage.binary_dilation(road & nb, iterations=2); m[:, :NX // 8 - 1] = False
tmp = out + '.full.png'
if not os.path.exists(tmp):
    subprocess.check_call([sys.executable, 'tools/region/render_pkl.py', rom, pk, '51,50,55,52,53,54', tmp])
full = np.array(Image.open(tmp).convert('RGB'))
L = Image.open(live).convert('RGB'); s = L.width / full.shape[1]
print('render', full.shape, 'live', L.size, 'scale', s, 'road spots', int((road & box).sum()))
crop = Image.fromarray(full[y0:y1, x0:x1]).resize((round((x1 - x0) * s), round((y1 - y0) * s)), Image.LANCZOS)
mk = Image.fromarray((np.kron(m[y0 // 8:y1 // 8, x0 // 8:x1 // 8], np.ones((8, 8))) * 255).astype(np.uint8)).resize(crop.size, Image.LANCZOS)
L.paste(crop, (round(x0 * s), round(y0 * s)), mk)
L.save(out, quality=88, method=6)

