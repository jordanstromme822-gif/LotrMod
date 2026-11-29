import json,sys,numpy as np
from PIL import Image
Image.MAX_IMAGE_PIXELS=None
full=Image.open('w3/full2.png')
out=[]
for k in sys.argv[1:]:
  j=json.load(open('capt/f%s.json'%k)); w,h=j['w'],j['h']
  fr=np.frombuffer(open('capt/f%s.rgb'%k,'rb').read(),np.uint8).reshape(h,w,3)
  ex,ey=j['ex'],j['ey']
  mine=np.array(full.crop((ex,ey,ex+w,ey+h)))
  # best offset search +-12
  best=None
  for dy in range(-12,13):
    for dx in range(-12,13):
      c=np.array(full.crop((ex+dx,ey+dy,ex+dx+w,ey+dy+h))).astype(int)
      e=np.abs(c-fr).mean()
      if best is None or e<best[0]: best=(e,dx,dy)
  e,dx,dy=best; mine=np.array(full.crop((ex+dx,ey+dy,ex+dx+w,ey+dy+h)))
  print(k,'off',dx,dy,'mean abs err',round(e,2),'exact px',(np.abs(mine.astype(int)-fr).sum(-1)==0).mean())
  out.append(np.concatenate([fr,np.zeros((h,6,3),np.uint8),mine],1))
im=np.concatenate([np.pad(o,((0,6),(0,0),(0,0))) for o in out],0)
Image.fromarray(im).resize((im.shape[1]*2,im.shape[0]*2),Image.NEAREST).save('cmp.png')
