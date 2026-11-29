# base picture (B over A, runtime palette) + the mountain layer's inputs as raw files for mtn_full.js
import numpy as np, json, zlib, sys
from PIL import Image
Image.MAX_IMAGE_PIXELS=None
L='../live/maps/x/'
pal=np.array(json.load(open(sys.argv[1]))[:256],np.uint32)
conv=lambda c: np.stack([(c&31)<<3|(c&31)>>2,(c>>5&31)<<3|(c>>5&31)>>2,(c>>10&31)<<3|(c>>10&31)>>2],-1).astype(np.uint8)
PC=conv(pal); PC.tofile('raw_pc.bin')
A=np.load('A.npy',mmap_mode='r'); B=np.load('B.npy',mmap_mode='r'); H,W=A.shape
with open('raw_base.rgb','wb') as f:
  for s in range(0,H,1024):
    b=np.asarray(B[s:s+1024]); a=np.asarray(A[s:s+1024]); f.write(PC[np.where(b>0,b,a)].tobytes())
meta={'W':W,'H':H}
for k,fn in [('rock','M51r.png'),('ground','M51g.png'),('plain','M51p.png'),('face','M51f.png'),('water','M51w.png')]:
  im=np.array(Image.open(L+fn).convert('RGBA')); im.tofile('raw_'+k+'.bin'); meta[k]=[im.shape[1],im.shape[0]]
json.dump(meta,open('raw_meta.json','w')); print(meta)
