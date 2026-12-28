# measures the shipped world: visual/collision mismatch and overlapping footprints. usage: diag.py <repo>
import json,sys,numpy as np,collections
from PIL import Image
from scipy import ndimage as ndi
R=sys.argv[1]+'/rpg/world/'
W=json.load(open(R+'world.json'));J=json.load(open(R+'props.json'));P=J['props'];N=list(P)
def foot(p):
    if p.get('poly'): return np.array(p['poly'],float)
    if p.get('rad'):
        a=np.linspace(0,2*np.pi,13)[:-1]; r=p['rad']*(0.75 if p['c']=='tree' else 1); return np.c_[np.cos(a),np.sin(a)]*r
F=[foot(P[n]) for n in N]
cls=collections.Counter(p['c'] for p in P.values()); print('classes',cls)
from shapely.geometry import Polygon,Point
from shapely.strtree import STRtree
from shapely import affinity
SOL=[f is not None and P[n]['c'] not in('deco','floor','gate') and P[n]['t']>=1.0 and 'bush' not in P[n]['b'] for f,n in zip(F,N)]
print('solid prop kinds',sum(SOL))
geo=[];nm=[];hid=0;tot=0;inv=0;blkcells=0;use=collections.Counter()
for k in W['blocks']:
    bi,bj=map(int,k.split('_'))
    if bi>=30: continue
    o=np.fromfile(R+'o_%s.bin'%k,'<i2').reshape(-1,3)
    d=np.asarray(Image.open(R+'d_%s.png'%k))[...,0]&1
    for i,x,z in o:
        use[P[N[i]]['b']]+=1
        if not SOL[i]: continue
        g=Polygon(F[i]+[x/16+bi*256,z/16+bj*256])
        if not g.is_valid: g=g.buffer(0)
        geo.append(g);nm.append(i)
        # walk through test : core of the footprint should be blocked
        cx,cz=x/16,z/16; a=int(cx*2);b=int(cz*2)
        if 0<=a<512 and 0<=b<512:
            tot+=1; hid+= d[b,a]==0
print('solid placed',tot,'centre walkable',hid)
t=STRtree(geo); q=t.query(geo,predicate='overlaps'); m=q[0]<q[1]; A,B=q[0][m],q[1][m]
c=collections.Counter(); n=0
for a,b in zip(A,B):
    ar=geo[a].intersection(geo[b]).area; mn=min(geo[a].area,geo[b].area)
    if ar>0.15*mn:
        n+=1; c[tuple(sorted((P[N[nm[a]]]['c'],P[N[nm[b]]]['c'])))]+=1
print('pairs overlapping >15% of the smaller',n,c.most_common(12))
print('most used',use.most_common(25)); print('kinds used',len(use))
