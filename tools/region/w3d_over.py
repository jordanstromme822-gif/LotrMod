#!/usr/bin/env python3
"""3D World picture of a region with its scattered pieces (the Westfold, 2026-12-17): the mountains step's region.png
(ground with the mountains drawn round it) with the forest step's trees, stones and tufts laid over it (the region.pkl
rendered by render_pkl.py; where it shows its blue-grey rock fill, the mountains picture stays), scaled to 3000 px on its
longest side.

python3 tools/region/w3d_over.py ROM MOUNTAINS_DIR FOREST_DIR LEVELS OUT.webp
"""
import os, subprocess, sys, tempfile
import numpy as np
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
rom, mdir, fdir, lv, out = sys.argv[1:6]
tmp = os.path.join(tempfile.mkdtemp(), 'f.png')
subprocess.check_call([sys.executable, os.path.join(os.path.dirname(__file__), 'render_pkl.py'), rom, os.path.join(fdir, 'region.pkl'), lv, tmp])
m = np.array(Image.open(os.path.join(mdir, 'region.png')).convert('RGB'))
f = np.array(Image.open(tmp).convert('RGB'))
h, w = min(m.shape[0], f.shape[0]), min(m.shape[1], f.shape[1])
m, f = m[:h, :w], f[:h, :w]
fill = (f == np.array([70, 100, 120], np.uint8)).all(-1)
a = np.where(fill[..., None], m, f)
# (the Wold) the levels' see-through water colours left on a bank tile beside the rock show as the river's own colour, as the
# page's water layer shows through them in play
see = ((a == np.array([0, 248, 248])) | (a == np.array([0, 0, 248]))).all(-1); a[see] = (60, 96, 100)
im = Image.fromarray(a)
s = 3000 / max(im.size)
im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS).save(out, quality=88, method=6)
print('picture', out, im.size, '->', round(im.width * s), round(im.height * s), 'shapes', m.shape, f.shape)
