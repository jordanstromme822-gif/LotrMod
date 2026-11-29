# decode the Isengard region (BMP2 slot data, R51data.wasm) into index maps: per 8px spot the tile pixel indices
import struct, numpy as np, sys, json
CPU=0x09C80000
b=open(sys.argv[1],'rb').read()
assert b[:4]==b'BMP2'; NZ=struct.unpack('<I',b[4:8])[0]
Z=[]
for s in range(NZ):
  sl,y0,y1,ca,cv,_,pTS,pLA,pLB=struct.unpack('<IiiIHHIII',b[8+32*s:40+32*s]); Z.append(dict(y0=y0,y1=y1,pTS=pTS,pLA=pLA,pLB=pLB))
def lst(p):
  o=p-CPU; n=struct.unpack('<H',b[o:o+2])[0]; return list(struct.unpack('<%dH'%n,b[o+2:o+2+2*n]))
LA=[lst(z['pLA']) for z in Z]; LB=[lst(z['pLB']) for z in Z]
o=Z[0]['pTS']-CPU
hdr=b[o:o+4]; chunks=[]; k=o+4
while True:
  z0,c,off=struct.unpack('<HHI',b[k:k+8])
  if z0!=0 or c==0 or c>1024: break
  chunks.append((c,off)); k+=8
  if off==4+8*len(chunks) : pass
# data_off = 4+8*nchunks
nch=len(chunks)
# sanity: first chunk offset should be 4+8*nch
assert chunks[0][1]==4+8*nch, (chunks[:3],nch)
nt=sum(c for c,_ in chunks)
pix=np.frombuffer(b[o+4+8*nch:o+4+8*nch+32*nt],dtype=np.uint8).reshape(nt,8,4)
T=np.zeros((nt,8,8),np.uint8); T[:,:,0::2]=pix&15; T[:,:,1::2]=pix>>4
p=o+4+8*nch+32*nt
def blob():
  global p
  while p%4: p+=1
  h=struct.unpack('<I',b[p:p+4])[0]; n=h>>8; d=b[p+4:p+4+n]; p+=4+n; return d,h&255
blobs=[blob() for _ in range(8)]
(lA,_),(lB,_),(mA,_),(meA,_),(mB,_),(meB,_),(defs,_),(col,_)=blobs
W,H=struct.unpack('<HH',mA[:4]); cellsA=np.frombuffer(mA[4:4+2*W*H],np.uint16).reshape(H,W)
cellsB=np.frombuffer(mB[4:4+2*W*H],np.uint16).reshape(H,W)
nm=struct.unpack('<I',meA[:4])[0]; metaA=np.frombuffer(meA[4:4+32*nm],np.uint16).reshape(nm,16)
nm=struct.unpack('<I',meB[:4])[0]; metaB=np.frombuffer(meB[4:4+32*nm],np.uint16).reshape(nm,16)
print('zones',[(z['y0'],z['y1']) for z in Z],'tiles',nt,'W,H',W,H,'metas',len(metaA),len(metaB))
np.savez_compressed('dec.npz',T=T,cellsA=cellsA,cellsB=cellsB,metaA=metaA,metaB=metaB,
  LA=np.array([np.pad(l,(0,2000-len(l))) for l in LA]),LB=np.array([np.pad(l,(0,2000-len(l))) for l in LB]),
  zy=np.array([[z['y0'],z['y1']] for z in Z]))
