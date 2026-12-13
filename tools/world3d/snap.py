import json,sys,math
t=json.load(open('/root/w/scripts/tiles18.json'))
A=json.load(open('/home/user/lotrmod/tools/world3d/anchors.json')); A.pop('_')
A['99']=[352,60,'Camps']; A['123']=[255,82,'White Mountains']
PAR={4:7,5:7,115:7,116:7,117:7,16:26,17:26,18:26,28:26,52:51,53:51,54:51,56:51,57:51,48:123,49:82,58:60,61:60,63:69,67:69,68:69,92:69,89:75,14:25,15:25,24:25}
SOLO={121:(-450,-650)}
R={r[0]:r[1:] for r in t['R']}
s=float(sys.argv[1]); M=300
# pieces: bbox of region + children (relative)
P={}
for at,(x,y,w,h) in R.items():
    xs=[(x,y,x+w,y+h)]+[(t[str(c)][0],t[str(c)][1],t[str(c)][0]+t[str(c)][2],t[str(c)][1]+t[str(c)][3]) for c,p in PAR.items() if p==at]
    bx0=min(b[0] for b in xs);by0=min(b[1] for b in xs);bx1=max(b[2] for b in xs);by1=max(b[3] for b in xs)
    cx,cy=x+w/2,y+h/2
    P[at]=dict(lore=A[str(at)][:2],name=A[str(at)][2],rel=(bx0-cx,by0-cy,bx1-cx,by1-cy),cur=(cx,cy))
for k,v in SOLO.items():
    x,y,w,h=t[str(k)][:4]; P[k]=dict(lore=v,name='Amon Sul',rel=(-w/2,-h/2,w/2,h/2),cur=(x+w/2,y+h/2))
# translation: keep Edoras's lore spot at Edoras's current centre
tx=P[114]['cur'][0]; ty=P[114]['cur'][1]
pos={k:[s*v['lore'][0]+tx, s*v['lore'][1]+ty] for k,v in P.items()}
goal={k:list(p) for k,p in pos.items()}
ks=list(P)
for it in range(4000):
    moved=False
    for i in range(len(ks)):
        for j in range(i+1,len(ks)):
            a,b=ks[i],ks[j]; ra,rb=P[a]['rel'],P[b]['rel']; pa,pb=pos[a],pos[b]
            ox=min(pa[0]+ra[2],pb[0]+rb[2])+M-max(pa[0]+ra[0],pb[0]+rb[0])
            oy=min(pa[1]+ra[3],pb[1]+rb[3])+M-max(pa[1]+ra[1],pb[1]+rb[1])
            if ox>0 and oy>0:
                moved=True
                if ox<oy:
                    d=1 if pa[0]<pb[0] or (pa[0]==pb[0] and a<b) else -1; pa[0]-=d*ox/2; pb[0]+=d*ox/2
                else:
                    d=1 if pa[1]<pb[1] or (pa[1]==pb[1] and a<b) else -1; pa[1]-=d*oy/2; pb[1]+=d*oy/2
    # pull back toward goal a little
    for k in ks: pos[k][0]+= (goal[k][0]-pos[k][0])*0.02; pos[k][1]+=(goal[k][1]-pos[k][1])*0.02
    if not moved and it>50: break
# final separation pass without pull
for it in range(20000):
    moved=False
    for i in range(len(ks)):
        for j in range(i+1,len(ks)):
            a,b=ks[i],ks[j]; ra,rb=P[a]['rel'],P[b]['rel']; pa,pb=pos[a],pos[b]
            ox=min(pa[0]+ra[2],pb[0]+rb[2])+M-max(pa[0]+ra[0],pb[0]+rb[0]); oy=min(pa[1]+ra[3],pb[1]+rb[3])+M-max(pa[1]+ra[1],pb[1]+rb[1])
            if ox>0 and oy>0:
                moved=True
                if ox<oy: d=1 if pa[0]<pb[0] else -1; pa[0]-=d*ox*0.6; pb[0]+=d*ox*0.6
                else: d=1 if pa[1]<pb[1] else -1; pa[1]-=d*oy*0.6; pb[1]+=d*oy*0.6
    if not moved: break
print('overlaps left' if moved else 'no overlaps')
off=[(P[k]['name'],math.hypot(pos[k][0]-goal[k][0],pos[k][1]-goal[k][1])/s) for k in ks]
for n,d in sorted(off,key=lambda x:-x[1]): print(f'{n:18s} {d:6.0f} mi')
json.dump({'s':s,'tx':tx,'ty':ty,'pos':{k:pos[k] for k in ks},'cur':{k:P[k]['cur'] for k in ks}},open(f'snap{int(s)}.json','w'))
