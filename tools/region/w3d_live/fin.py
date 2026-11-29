import numpy as np, json, io, base64, sys
from PIL import Image
Image.MAX_IMAGE_PIXELS=None
M=json.load(open('raw_meta.json'))
img=np.fromfile('raw_out.rgb',np.uint8).reshape(M['H'],M['W'],3)
Ot=json.load(open('orthanc.json'))
top=np.array(Image.open(io.BytesIO(base64.b64decode(Ot['top']))).convert('RGBA'))
shd=np.array(Image.open(io.BytesIO(base64.b64decode(Ot['shadow']))).convert('RGBA'))[...,0].astype(np.uint32)
y0,x0=Ot['sy'],Ot['sx']; reg=img[y0:y0+Ot['sh'],x0:x0+Ot['sw']].astype(np.uint32)
img[y0:y0+Ot['sh'],x0:x0+Ot['sw']]=(reg*(255-shd[...,None])>>8).astype(np.uint8)
y0,x0=Ot['y'],Ot['x']; sub=img[y0:y0+Ot['h'],x0:x0+Ot['w']]; op=top[...,3]>=128; sub[op]=top[...,:3][op]
Image.fromarray(img).save(sys.argv[1]); print('ok')
