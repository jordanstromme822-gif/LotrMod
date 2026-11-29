import numpy as np
d=np.load('dec.npz'); T=d['T']; zy=d['zy']
def layer(cells,meta,L):
  H,W=cells.shape; out=np.zeros((H*32,W*32),np.uint8)
  for cy in range(H):
    py=cy*32; z=next(i for i,(a,b) in enumerate(zy) if a<=py<b)
    lst=L[z]
    m=meta[cells[cy]]            # W x 16
    slot=m&1023; hf=(m>>10)&1; vf=(m>>11)&1; pr=(m>>12)&15
    t=lst[slot]                  # W x 16 tile idx
    tiles=T[t]                   # W,16,8,8
    tiles=np.where(hf[...,None,None]==1,tiles[...,::-1],tiles)
    tiles=np.where(vf[...,None,None]==1,tiles[...,::-1,:],tiles)
    v=np.where(tiles>0,tiles+(pr[...,None,None]*16),0).astype(np.uint8)
    # arrange W x 4x4 x 8x8 -> 32 x W*32
    v=v.reshape(-1,4,4,8,8).transpose(1,3,0,2,4).reshape(32,-1)
    out[py:py+32]=v
  return out
A=layer(d['cellsA'],d['metaA'],d['LA']); B=layer(d['cellsB'],d['metaB'],d['LB'])
np.save('A.npy',A); np.save('B.npy',B); print(A.shape, (B>0).mean())
