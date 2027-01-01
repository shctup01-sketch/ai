# nature2.webp: the druid's attack pictures made new (tools/fx/earth.py); the tree, the wreath, the glade and the clusters stay as tools/fx/nature2.py made them
# python tools/fx/earth_pack.py <old nature2.webp> <folder of renders> <out.webp>   prints the table for the page (N2A)
import sys,os
import numpy as np
from PIL import Image
OLD,IN,OUT=sys.argv[1:4]; o=Image.open(OLD).convert('RGBA'); K={'tree':(0,640,400,480,5,5),'wreath':(0,1600,512,512,1,1),'gl':(0,2332,144,176,8,8),'clus':(0,2508,240,128,8,8)}
W=2016; G=[]   # name, pictures, w, h
for n,p,c in (('spkf','rt_f',12),('spkb','rt_b',12),('clod','clod',14),('brk','brk',10),('lance','lnc',8),('shard','chunk',8)): G.append((n,[Image.open(os.path.join(IN,f'{p}_{i}.png')).convert('RGBA') for i in range(c)]))
for n,(x,y,w,h,c,k) in K.items(): G.append((n,[o.crop((x+i*w,y,x+(i+1)*w,y+h)) for i in range(k)]))
def dull(im):   # leaves of this land are dull: moss and old ochre, darker in the folds
    a=np.asarray(im).astype(np.float32)/255; c=a[...,:3]; L=(c*[.3,.59,.11]).sum(-1)[...,None]; c=L+(c-L)*.60; c=c*np.array([.80,.74,.66])*(.62+.42*L); a[...,:3]=np.clip(c,0,1); return Image.fromarray((a*255+.5).astype(np.uint8),'RGBA')
def tight(P):   # the empty rim cut off evenly on both sides, so that the middle stays the middle
    w,h=P[0].size; m=[w,h]
    for im in P:
        b=im.getchannel('A').point(lambda v:255*(v>6)).getbbox()
        if b: m=[min(m[0],b[0],w-b[2]),min(m[1],b[1],h-b[3])]
    x,y=m[0]//2*2,m[1]//2*2; return [im.crop((x,y,w-x,h-y)) for im in P]
def lift(im,g,t=(1.08,1.0,.86)):   # the field is dark and the wood has to be seen on it: brighter where the light falls, the folds stay dark
    a=np.asarray(im).astype(np.float32)/255; c=a[...,:3]; L=(c*[.3,.59,.11]).sum(-1)[...,None]; a[...,:3]=np.clip(c*np.array(t)*(1+(g-1)*np.clip(L/.30,0,1)),0,1)**.96; return Image.fromarray((a*255+.5).astype(np.uint8),'RGBA')
G=[(n,[lift(im,{'spkf':1.75,'spkb':1.5,'clod':1.9,'brk':1.6,'lance':1.9,'shard':1.7}[n]) for im in P] if n in ('spkf','spkb','clod','brk','lance','shard') else P) for n,P in G]
FULL={n:P[0].height for n,P in G}; G=[(n,tight(P) if n in ('spkf','spkb','clod','brk') else [dull(im) for im in P] if n in ('tree','wreath','gl','clus') else P) for n,P in G]
R=[]; y=0; T={}; free=[]
for n,P in sorted(G,key=lambda g:-g[1][0].height):
    w,h=P[0].size; cols=min(len(P),W//w); rows=-(-len(P)//cols)
    f=next((f for f in free if f[2]>=w*len(P) and f[3]>=h),None)
    if f: x0,y0=f[0],f[1]; cols=len(P); rows=1; f[0]+=w*len(P); f[2]-=w*len(P)
    else: x0,y0=0,y; y+=rows*h; free.append([cols*w,y0,W-cols*w,rows*h]); last=len(P)-(rows-1)*cols; rows>1 and last<cols and free.append([last*w,y0+(rows-1)*h,(cols-last)*w,h])
    T[n]=[x0,y0,w,h,cols]+([FULL[n]] if FULL[n]!=h else []); R+=[(im,x0+i%cols*w,y0+i//cols*h) for i,im in enumerate(P)]
s=Image.new('RGBA',(W,y),(0,0,0,0))
for im,x,yy in R: s.paste(im,(x,yy))
s.save(OUT,quality=90,alpha_quality=94,method=6); print(s.size,os.path.getsize(OUT)//1024,'KB'); t='const N2A = {'+', '.join(f'{k}: {v}' for k,v in T.items())+'};'; print(t); open(OUT[:-len('nature2.webp')]+'n2a.txt','w').write(t)
b=[im.getchannel('A').point(lambda a:255*(a>60)).getbbox() for im in dict(G)['lance']]; print('lance tip',[round(x[2]/384,3) for x in b],'mid',[round((x[1]+x[3])/2/96,2) for x in b])
