# the drop's far valley for a still overview: the page's plain keeps its terraces, which a still map would show stamped
# again every 680 px, so the overview uses the plain's own grass only, put together from clean 64 px pieces at random
import numpy as np, json
from PIL import Image
from scipy import ndimage
p=np.array(Image.open('../live/maps/x/M51p.png').convert('RGB')).astype(np.float32)
H,W=p.shape[:2]
lum=p.mean(-1); sm=ndimage.uniform_filter(lum,15,mode='wrap')
gr=ndimage.generic_filter if False else None
# clean = local mean and spread near the grass's own
dev=np.abs(sm-np.median(sm)); sd=np.sqrt(np.maximum(ndimage.uniform_filter(lum*lum,15)-ndimage.uniform_filter(lum,15)**2,0))
bad=(dev>12)|(sd>np.percentile(sd,85)); bad=ndimage.binary_dilation(bad,iterations=6)
B,OV=64,16; st=B-OV
cands=[(y,x) for y in range(0,H-B,8) for x in range(0,W-B,8) if not bad[y:y+B,x:x+B].any()]
print('clean pieces',len(cands))
rng=np.random.default_rng(7); N=2048
out=np.zeros((N+B,N+B,3),np.float32); wsum=np.zeros((N+B,N+B),np.float32)
ramp=np.minimum(1,np.minimum(np.arange(B)+1,B-np.arange(B))/OV); w2=np.outer(ramp,ramp)
for y in range(-OV,N,st):
  for x in range(-OV,N,st):
    cy,cx=cands[rng.integers(len(cands))]; pc=p[cy:cy+B,cx:cx+B]
    yy,xx=y+OV,x+OV; out[yy:yy+B,xx:xx+B]+=pc*w2[...,None]; wsum[yy:yy+B,xx:xx+B]+=w2
g=(out/np.maximum(wsum,1e-6)[...,None])[OV:OV+N,OV:OV+N]
# blending softens the grain; give back the source's own contrast
m=g.mean((0,1)); src_sd=p[~bad].std(0); g=(g-m)*(src_sd/g.reshape(-1,3).std(0))+m
g=g.clip(0,255).astype(np.uint8)
Image.fromarray(g).save('grass.png')
a=np.dstack([g,np.full(g.shape[:2],255,np.uint8)]); a.tofile('raw_plain.bin')
M=json.load(open('raw_meta.json')); M['plain']=[N,N]; json.dump(M,open('raw_meta.json','w'))
# the plain's own bushes and stones, scattered at random spots (each piece keeps its look, never flipped)
lab,n=ndimage.label(bad)
pieces=[]
for i,sl in enumerate(ndimage.find_objects(lab)):
  h,w=sl[0].stop-sl[0].start,sl[1].stop-sl[1].start
  if 20<=h<=80 and 20<=w<=80 and sl[0].start>0 and sl[1].start>0 and sl[0].stop<H and sl[1].stop<W:
    mk=ndimage.binary_erosion(lab[sl]==i+1,iterations=3); mk=ndimage.gaussian_filter(mk.astype(np.float32),1.5)
    pieces.append((p[sl],mk))
print('pieces',len(pieces))
g=g.astype(np.float32)
for k in range(70):
  pc,mk=pieces[rng.integers(len(pieces))]; h,w=mk.shape; y=rng.integers(0,N-h); x=rng.integers(0,N-w)
  g[y:y+h,x:x+w]=g[y:y+h,x:x+w]*(1-mk[...,None])+pc*mk[...,None]
g=g.clip(0,255).astype(np.uint8); Image.fromarray(g).save('grass.png')
a=np.dstack([g,np.full(g.shape[:2],255,np.uint8)]); a.tofile('raw_plain.bin')
