#!/usr/bin/env python3
"""Region border map (2026-11-22, made a tool 2026-12-04): which region owns each 100 px square of the world.

    python3 tools/region/borders.py LAYOUT.json OUT.npy

LAYOUT.json: the levels at their 3D World places (tools/region/world-layout.json: l, name, x, y, w, h in game px).
Each square goes to the region whose nearest level is closest (halls under the mountains, Moria and the Paths of
the Dead, own no surface) (REG below: each region's outdoor and indoor levels).
Land = squares within 1600 px of a level, plus a 1300 px wide corridor between each pair of neighbouring regions
(PAIRS: the lore feature that forms their border), closed, holes filled and smoothed. OUT.npy: int region index
(REG order), -1 = no land; grid origin (-2500, -2500), 100 px squares, as the region configs' "grid" says.
This is picture 19's border map; tools/region/region.py reads it as a region config's "own".
"""
import json, math, sys
import numpy as np
from scipy import ndimage
REG = {
 'Isengard':dict(out=[50,51,55],inn=[52,53,54,56,57]),
 'Fangorn':dict(out=[36,37,38,39],inn=[]),
 'Moria':dict(out=[],inn=[49,81,82,83,84]),
 'Amon Sul':dict(out=[121],inn=[]),
 "Helm's Deep":dict(out=[46,47],inn=[]),
 'Rohan':dict(out=[108,109,110,111,112,113,114],inn=[]),
 'Dunharrow':dict(out=[19,20,21,22,23],inn=[]),
 'Dimholt':dict(out=[30,31,32,34],inn=[]),
 'Paths of the Dead':dict(out=[],inn=[85,86,87,88]),
 'White Mountains':dict(out=[122,123,124,125,126,127,128,129],inn=[48]),
 'Minas Tirith':dict(out=[63,69,71,72,73,68],inn=[67]),
 'Harlond':dict(out=[24,25],inn=[14,15]),
 'Pelargir':dict(out=[0,1,2,3],inn=[]),
 'Pelennor':dict(out=[90,91,92,93,94,95,96,97,98,99,100,101,102,103,104,105,106,107],inn=[]),
 'Ithilien':dict(out=[60,61],inn=[]),
 'Black Gate':dict(out=[58,59],inn=[]),
 'Morgul':dict(out=[74,75,76,77,78,79,80],inn=[89]),
 'Cirith Ungol':dict(out=[6,7,8,10,12,13,9],inn=[4,5,115,116,117]),
 'Gorgoroth':dict(out=[40,41,42,43],inn=[]),
 'Mount Doom':dict(out=[26,27,29],inn=[16,17,18,28]),
}
rows = {r['l']: r for r in json.load(open(sys.argv[1]))}
G = 100                                       # grid step, game px
X0, Y0, X1, Y1 = -2500, -2500, 79500, 31800
nx, ny = (X1 - X0) // G, (Y1 - Y0) // G
xs = X0 + G * (np.arange(nx) + .5); ys = Y0 + G * (np.arange(ny) + .5)
XX, YY = np.meshgrid(xs, ys)
names = list(REG)
def rdist(l):
    r=rows[l]; dx=np.maximum(0,np.maximum(r['x']-XX,XX-(r['x']+r['w']))); dy=np.maximum(0,np.maximum(r['y']-YY,YY-(r['y']+r['h']))); return np.hypot(dx,dy)
D=np.stack([np.min([rdist(l) for l in REG[n]['out']+REG[n]['inn']],axis=0) for n in names])
dmin=np.min(D,axis=0)
UNDER={'Moria','Paths of the Dead'}            # halls under the mountains: their surface goes to the neighbouring regions
D2=D.copy()
for i,n in enumerate(names):
    if n in UNDER: D2[i]=1e9
own=np.argmin(D2,axis=0)
# neighbouring pairs joined by land, with the lore feature that forms their border
PAIRS={("Isengard","Helm's Deep"):"Fords of Isen",("Isengard","Fangorn"):"Eaves of Fangorn",
 ("Fangorn","Rohan"):"The Entwash",("Moria","Amon Sul"):"Misty Mountains",("Fangorn","Moria"):"Misty Mountains",
 ("Helm's Deep","Rohan"):"Westfold Vale",("Helm's Deep","Dimholt"):"Deeping-coomb hills",("Rohan","Dimholt"):"The Snowbourne",
 ("Dimholt","Dunharrow"):"Firienfeld slopes",("Dunharrow","Paths of the Dead"):"The Dark Door",("Rohan","White Mountains"):"Ered Nimrais",
 ("White Mountains","Minas Tirith"):"Mindolluin",("Minas Tirith","Harlond"):"Rammas Echor",("Harlond","Pelargir"):"Lebennin shore",
 ("Minas Tirith","Pelennor"):"The Great Gate",("Pelennor","Morgul"):"Anduin at Osgiliath",("Pelennor","Ithilien"):"Anduin crossing",
 ("Ithilien","Black Gate"):"Dagorlad",("Ithilien","Morgul"):"Crossroads of Ithilien",("Morgul","Cirith Ungol"):"Ephel Duath",
 ("Cirith Ungol","Gorgoroth"):"The Morgai",("Gorgoroth","Mount Doom"):"Plateau of Gorgoroth",("White Mountains","Dunharrow"):"Ered Nimrais",
 ("Harlond","White Mountains"):"Lossarnach"}
land=dmin<=1600
def closest(a,b):
    best=None
    for la in REG[a]['out']+REG[a]['inn']:
        for lb in REG[b]['out']+REG[b]['inn']:
            ra,rb=rows[la],rows[lb]
            ca=(ra['x']+ra['w']/2,ra['y']+ra['h']/2); cb=(rb['x']+rb['w']/2,rb['y']+rb['h']/2)
            pa=(min(max(cb[0],ra['x']),ra['x']+ra['w']),min(max(cb[1],ra['y']),ra['y']+ra['h']))
            pb=(min(max(pa[0],rb['x']),rb['x']+rb['w']),min(max(pa[1],rb['y']),rb['y']+rb['h']))
            pa=(min(max(pb[0],ra['x']),ra['x']+ra['w']),min(max(pb[1],ra['y']),ra['y']+ra['h']))
            d=math.dist(pa,pb)
            if best is None or d<best[0]: best=(d,pa,pb)
    return best
corr={}
for (a,b),lbl in PAIRS.items():
    d,pa,pb=closest(a,b); corr[(a,b)]=(pa,pb)
    ax,ay=pa; bx,by=pb; vx,vy=bx-ax,by-ay; L2=vx*vx+vy*vy or 1
    t=np.clip(((XX-ax)*vx+(YY-ay)*vy)/L2,0,1); dd=np.hypot(XX-(ax+t*vx),YY-(ay+t*vy))
    land|=dd<=1300
# fill small holes
land=ndimage.binary_closing(land,iterations=6); land=ndimage.binary_fill_holes(land)
land=ndimage.binary_opening(land,iterations=2)
# smooth the ownership boundaries (majority filter)
oh=np.stack([(own==i) for i in range(len(names))]).astype(float)
oh=np.stack([ndimage.uniform_filter(o,9) for o in oh]); own=np.argmax(oh,axis=0)
np.save(sys.argv[2], np.where(land, own, -1))
print('land squares', int(land.sum()))
