# do neighbouring blocks agree along the edge they share?  python seam.py <rpg/world>
import sys,json,os,numpy as np
from PIL import Image
W=sys.argv[1];w=json.load(open(W+'/world.json',encoding='utf8'));B={tuple(map(int,k.split('_'))):k for k in w['blocks']}
def t(k): 
    f=f'{W}/t_{k}.webp';return np.asarray(Image.open(f).convert('RGB')).astype(int) if os.path.exists(f) else None
def x(k):
    f=f'{W}/x_{k}.webp'
    if not os.path.exists(f): return None
    fl=w['blocks'][k][2]['fl'];X=np.asarray(Image.open(f).convert('RGB')).astype(int);return {n:X[257*((i-1)//3):][:257,:,(i-1)%3] for i,n in enumerate(fl) if i}
R=[];Q=[]
for (i,j),k in B.items():
    for d,(a,b) in (((1,0),(np.s_[:,-1],np.s_[:,0])),((0,1),(np.s_[-1],np.s_[0]))):
        q=B.get((i+d[0],j+d[1]))
        if not q: continue
        T,U=t(k),t(q)
        if T is not None and U is not None and T.shape==U.shape: e=np.abs(T[a]-U[b]).max(-1);R.append((e.max(),round(e.mean(),1),k,q))
        elif (T is None)!=(U is None): Z=T[a] if T is not None else U[b];e=np.abs(Z-128).max(-1);R.append((e.max(),round(e.mean(),1),k,q,'one has no tint'))
        X,Y=x(k),x(q)
        if X and Y:
            for n in set(X)|set(Y):
                if n in X and n in Y: e=np.abs(X[n][a]-Y[n][b])
                else: e=(X[n][a] if n in X else Y[n][b])
                if e.max()>40: Q.append((int(e.max()),round(float(e.mean()),1),k,q,w['floors'][n]['im'],'both' if n in X and n in Y else 'one'))
R.sort(reverse=True,key=lambda r:r[1]);Q.sort(reverse=True,key=lambda r:r[1]);print('tint edges',len(R),'over 4 on average:',sum(r[1]>4 for r in R));print(*R[:12],sep='\n');print('floors',len(Q));print(*Q[:10],sep='\n')
