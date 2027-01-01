# 박하빛 풀과 잎을 햇빛 받은 풀빛으로 (nature, nature2). mana2.py 다음에 돌린다
import numpy as np
from PIL import Image
for a,b in (('in_nature0.webp','in/nature.webp'),('in/nature2.webp','in/nature2.webp')):
    A=np.asarray(Image.open(a).convert('RGBA')).astype(np.float32); r,g,bl=A[...,0],A[...,1],A[...,2]; k=np.clip((g-np.maximum(r,bl)*1.0)/24,0,1); m=np.clip((bl-r*.9)/20,0,1)*np.clip((g-bl+12)/20,0,1); k=np.maximum(k,m)
    L=.3*r+.59*g+.11*bl; G=g*.9+L*.1; R2=np.maximum(r,G*.76); B2=np.minimum(bl,G*.58); q=np.dstack([r+(R2-r)*k,g+(G*.93-g)*k,bl+(B2-bl)*k]); hi=q.max(2); q*=(1/(1+.16*k*np.clip((hi-130)/110,0,1)))[...,None]
    A[...,:3]=np.clip(q,0,255); Image.fromarray(A.round().astype('uint8')).save(b,quality=90,alpha_quality=95,method=6)
