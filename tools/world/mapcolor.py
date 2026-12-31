# 큰 지도의 색을 바닥의 색과 자리가 바뀐 만큼 고침: python mapcolor.py <옛 땅> <새 땅>
import json,sys,os,numpy as np
from PIL import Image
A,B=sys.argv[1:3];a,b=(json.load(open(f'{w}/world.json',encoding='utf8')) for w in (A,B));m=b['map'];im=np.asarray(Image.open(f'{A}/map.webp').convert('RGB'),float);h,w=im.shape[:2];print(im.shape,m)
R=np.ones((h,w,3));X=m['x']+(np.arange(w)+.5)*m['w']/w;Z=m['z']+(np.arange(h)+.5)*m['h']/h
for k,q in b['blocks'].items():
    i,j=map(int,k.split('_'))
    if i>20 or len(q)<3 or not q[2].get('fl'): continue
    fl=q[2]['fl'];x=np.nonzero((X>=i*256)&(X<(i+1)*256))[0];z=np.nonzero((Z>=j*256)&(Z<(j+1)*256))[0]
    if not len(x) or not len(z): continue
    O,N=([np.array(d['floors'][n]['c'],float) for n in fl] for d in (a,b));o=np.broadcast_to(O[0],(len(z),len(x),3)).copy();n=np.broadcast_to(N[0],o.shape).copy()
    if len(fl)>1:
        F,G=(np.asarray(Image.open(f'{w_}/x_{k}.webp').convert('RGB'),float)/255 for w_ in (A,B));u=np.round(X[x]-i*256).astype(int);v=np.round(Z[z]-j*256).astype(int)
        for c in range(1,len(fl)): t,y=(e[(c-1)//3*257+v[:,None],u[None,:],(c-1)%3][...,None] for e in (F,G));o+=(O[c]-o)*t;n+=(N[c]-n)*y
    R[z[0]:z[-1]+1,x[0]:x[-1]+1]=np.clip(n/o,.6,1.7)
from PIL import ImageFilter
q=np.asarray(Image.fromarray(im.astype('uint8')).filter(ImageFilter.GaussianBlur(3)),float);t=np.clip(((np.minimum(q[...,0],q[...,1])-q[...,2])/np.maximum(q.max(2),1)-.12)/.22,0,1)[...,None];R=1+(R-1)*t
r=np.clip(im*R,0,255).round().astype('uint8');Image.fromarray(r).save(f'{B}/map.webp',quality=88,method=6);print(R.min((0,1)).round(2),R.max((0,1)).round(2),os.path.getsize(f'{A}/map.webp'),os.path.getsize(f'{B}/map.webp'))

