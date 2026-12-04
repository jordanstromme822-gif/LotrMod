#!/usr/bin/env python3
"""3D World picture of a region straight from tools/region/mountains.py's preview (Helm's Deep, 2026-12-04): its
region.png already shows the ground with the mountains drawn round it, so it is only scaled to 3000 px on its longest
side and saved as webp.

python3 tools/region/w3d_preview.py MOUNTAINS_DIR OUT.webp
"""
import os, sys
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
mdir, out = sys.argv[1:3]
im = Image.open(os.path.join(mdir, 'region.png')).convert('RGB')
s = 3000 / max(im.size)
im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS).save(out, quality=88, method=6)
print('picture', out, im.size, '->', round(im.width * s), round(im.height * s))
