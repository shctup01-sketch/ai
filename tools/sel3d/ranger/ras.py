import json, numpy as np
from PIL import Image
import os; DIR=os.environ['RANGER']+'/'; SKIN=os.environ.get('SKIN','')+'/'; D=DIR
def load(id):
    r=json.load(open(D+id+'.json')); return {k:np.array(r[k],dtype=np.int64 if k=='I' else np.float64) for k in 'PUNHI'}|{'head':r.get('head'),'img':np.asarray(Image.open(D+id+'_c.img').convert('RGB'),dtype=np.float64)}
def samp(im,u,v):
    h,w=im.shape[:2]; x=u%1*w-.5; y=v%1*h-.5; x0=np.floor(x).astype(int); y0=np.floor(y).astype(int); fx=(x-x0)[...,None]; fy=(y-y0)[...,None]; g=lambda a,b: im[np.clip(b,0,h-1),np.clip(a,0,w-1)]
    return (g(x0,y0)*(1-fx)+g(x0+1,y0)*fx)*(1-fy)+(g(x0,y0+1)*(1-fx)+g(x0+1,y0+1)*fx)*fy
def front(m,cx,cy,half,N,zmin=None):   # looks along -z at the face (+z to the front); returns colour, depth, triangle
    P=m['P'].reshape(-1,3); U=m['U'].reshape(-1,2); I=m['I'].reshape(-1,3); X=(P[:,0]-cx)/half*N/2+N/2; Y=(cy-P[:,1])/half*N/2+N/2; Z=P[:,2]
    zb=np.full((N,N),-1e9); uv=np.zeros((N,N,2)); tid=np.full((N,N),-1)
    for t,(a,b,c) in enumerate(I):
        x=X[[a,b,c]]; y=Y[[a,b,c]]
        if x.max()<0 or y.max()<0 or x.min()>N or y.min()>N: continue
        d=(y[1]-y[2])*(x[0]-x[2])+(x[2]-x[1])*(y[0]-y[2])
        if abs(d)<1e-9: continue
        x0,x1=max(0,int(x.min())),min(N-1,int(x.max())+1); y0,y1=max(0,int(y.min())),min(N-1,int(y.max())+1)
        gx,gy=np.meshgrid(np.arange(x0,x1+1)+.5,np.arange(y0,y1+1)+.5); w0=((y[1]-y[2])*(gx-x[2])+(x[2]-x[1])*(gy-y[2]))/d; w1=((y[2]-y[0])*(gx-x[2])+(x[0]-x[2])*(gy-y[2]))/d; w2=1-w0-w1
        z=w0*Z[a]+w1*Z[b]+w2*Z[c]; s=zb[y0:y1+1,x0:x1+1]; k=(w0>=-1e-6)&(w1>=-1e-6)&(w2>=-1e-6)&(z>s); s[k]=z[k]
        uv[y0:y1+1,x0:x1+1][k]=(w0[...,None]*U[a]+w1[...,None]*U[b]+w2[...,None]*U[c])[k]; tid[y0:y1+1,x0:x1+1][k]=t
    c=samp(m['img'],uv[...,0],uv[...,1]); c[tid<0]=0; return c,zb,tid
