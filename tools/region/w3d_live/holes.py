# pixels where both region layers are see-through (the engine leaves whatever was there): take the nearest solid ground
import numpy as np
from scipy import ndimage
b=np.memmap('raw_base.rgb',np.uint8,'r+',shape=(16000,7392,3))
A=np.load('A.npy',mmap_mode='r');B=np.load('B.npy',mmap_mode='r')
S,MG=1024,64
for s in range(0,16000,S):
  a0=max(0,s-MG);a1=min(16000,s+S+MG)
  z=(np.asarray(A[a0:a1])==0)&(np.asarray(B[a0:a1])==0)
  if not z[s-a0:s-a0+S].any(): continue
  blk=np.array(b[a0:a1]); key=(blk==[0,0,8]).all(-1)
  bad=z|key
  _,(iy,ix)=ndimage.distance_transform_edt(bad,return_indices=True)
  fill=blk[iy,ix]; out=np.where(z[...,None],fill,blk)
  b[s:min(16000,s+S)]=out[s-a0:s-a0+min(S,16000-s)]
b.flush(); print('ok')
