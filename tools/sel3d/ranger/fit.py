from ras import *
import mask as M
from scipy import ndimage as ndi
from scipy.interpolate import RegularGridInterpolator as RG
G,X,Y,za,ta,ca,oval=[np.load(D+'mask.npz')[k] for k in ('G','X','Y','za','ta','ca','oval')]; N=G.shape[0]
G=np.where((Y>1572)&(np.abs(X)>16),ndi.gaussian_filter(G,7),G); G=ndi.gaussian_filter(G,.8)
hair=M.hairy(ca)&~M.keep&(Y>1558)&(ta>=0); lim=np.where(hair,za-1.,1e3); G2=np.minimum(G,ndi.minimum_filter(lim,5)); ddn=ndi.gaussian_filter(np.minimum(0,G2-G),3); print('pushed under the hair, mm',ddn.min().round(1)); G=G+np.minimum(ddn,0)
gy,gx=np.gradient(ndi.gaussian_filter(G,1),.5); steep=np.hypot(gx,gy); dom=oval&(steep<3.2); lab,n=ndi.label(dom); dom=ndi.binary_fill_holes(lab==lab[N//2,N//2]); dom=ndi.binary_opening(dom,iterations=6); dt=ndi.distance_transform_edt(dom)*.5; print('domain y',Y[dom].min(),Y[dom].max(),'x',X[dom].max())
Z=G-3.2*np.clip(1-dt/3.5,0,1)**2
ys=Y[::-1,0]; xs=X[0]; f=lambda A:RG((ys,xs),A[::-1],bounds_error=False,fill_value=None)
_,(iy,ix)=ndi.distance_transform_edt(~dom,return_indices=True); sX,sY=ndi.gaussian_filter(X[iy,ix],0),ndi.gaussian_filter(Y[iy,ix],0); st=1.7; gx=np.arange(-56,56.1,st); gy=np.arange(1484,1626,st); fz,fd=f(Z),f(dt); id={}; V=[]; T=[]
def vid(i,j):
    if (i,j) not in id:
        id[i,j]=len(V); x,y=gx[i],gy[j]
        if float(fd((y,x)))<=.3: c_=int(np.clip((x/140+.5)*N,0,N-1)); r_=int(np.clip((.5-(y-1555)/140)*N,0,N-1)); x,y=float(X[iy[r_,c_],ix[r_,c_]]),float(Y[iy[r_,c_],ix[r_,c_]])
        V.append((x,y,float(fz((y,x)))))
    return id[i,j]
for i in range(len(gx)-1):
    for j in range(len(gy)-1):
        if min(float(fd((gy[j+b],gx[i+a]))) for a in(0,1) for b in(0,1))>-1 and max(float(fd((gy[j+b],gx[i+a]))) for a in(0,1) for b in(0,1))>.3: a,b,c,d=vid(i,j),vid(i+1,j),vid(i+1,j+1),vid(i,j+1); T+= [(a,b,c),(a,c,d)] if (i+j)%2 else [(a,b,d),(b,c,d)]
V=np.array(V); T=np.array(T); rim=np.array([float(fd((v[1],v[0])))<1.2 for v in V]); nb=[set() for _ in V]
for t in T:
    for k in range(3): nb[t[k]]|={t[k-1],t[k-2]}
for _ in range(14):   # an even outline
    W_=V.copy()
    for i in np.where(rim)[0]: q_=[k for k in nb[i] if rim[k]]; W_[i,:2]=.5*V[i,:2]+.5*V[q_,:2].mean(0) if len(q_)>1 else V[i,:2]
    V=W_
V[:,2]=np.minimum(V[:,2],fz(V[:,1::-1])); ar=np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]]); T=T[ar[:,2]>1e-3]
nn=np.zeros_like(V); fn=np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]]); [np.add.at(nn,T[:,k],fn) for k in range(3)]; nn/=np.maximum(1e-9,np.linalg.norm(nn,axis=1,keepdims=True)); uv=np.stack([(V[:,0]+75)/150,(1550+75-V[:,1])/150],1); print('mask',len(V),len(T))
m=load('archer-f'); P=m['P'].reshape(-1,3)*1000; I=m['I'].reshape(-1,3); H=m['H']; U=m['U'].reshape(-1,2); q=np.stack([P[:,1],P[:,0]],1); inb=(np.abs(P[:,0])<60)&(P[:,1]>1482)&(P[:,1]<1625)&(P[:,2]>0)&(H>.4); g=np.where(inb,f(G)(np.where(inb[:,None],q,[1550,0])),0); d=np.where(inb,fd(np.where(inb[:,None],q,[1550,0])),0)
col=samp(m['img'],*np.stack([U[I].mean(1)[:,0],U[I].mean(1)[:,1]])); dark=M.hairy(col[:,None])[:,0]; hv=np.zeros(len(P),bool); hv[I[dark&(P[I][:,:,1].mean(1)>1560)].ravel()]=True
eyes=(np.abs(np.abs(P[:,0])-32)<19)&(np.abs(P[:,1]-1566)<10); lock=(hv&~eyes)|(P[:,2]>g+3.5)&(P[:,1]>1572)
mv=inb&(d>0)&~lock&(P[:,2]>g-30); P2=P.copy(); P2[mv,2]=np.minimum(P[mv,2],g[mv]-3.6*np.clip(d[mv]/3,0,1)); print('old skin put back',mv.sum())
# pale tips of the locks over the forehead become hair: repaint their texels
img=m['img'].copy(); im=Image.fromarray(np.zeros(img.shape[:2],'uint8')); from PIL import ImageDraw; dr=ImageDraw.Draw(im); W=img.shape[1]; c3=P2[I].mean(1); gc=f(G)(np.stack([np.clip(c3[:,1],1482,1624),np.clip(c3[:,0],-68,68)],1)); L=(H[I].mean(1)>.4)&(np.abs(c3[:,0])<72)&(c3[:,1]>1545)&(c3[:,1]<1640)&(c3[:,2]>gc+.2)&(c3[:,2]>5); red=(col[:,0]-col[:,1]>45)&(col[:,0]<170); L&=~red; lm=col@np.array([.3,.59,.11]); gone=L&(lm>176)&(c3[:,0]>-19)&(c3[:,0]<27)&(c3[:,1]>1577)&(c3[:,1]<1624); gone|=L&(lm>150)&(np.abs(c3[:,0]-1)<17)&(c3[:,1]>1566)&(c3[:,1]<1592); gone|=L&(lm>112)&(np.abs(c3[:,0])<30)&(c3[:,1]>1568)&(c3[:,1]<1585); L&=~gone; under=mv[I].all(1)&(d[I].min(1)>5); gone|=under; print('hidden skin taken out',under.sum()); print('old forehead taken out',gone.sum()); print('lock faces',L.sum())
for t in U[I[L]]: dr.polygon([(a*W,b*W) for a,b in t],fill=255,outline=255)
k=np.asarray(im)/255.; k=ndi.gaussian_filter(k,.6); lum=img@np.array([.3,.59,.11]); pale=np.clip((lum-95)/50,0,1)*k; hc=np.array([88,64,58.])*(.72+.5*np.clip(lum/255,0,1))[...,None]; img=img*(1-pale[...,None])+hc*pale[...,None]
ao=np.asarray(Image.open(SKIN+'archer-f_orm.png').convert('RGB'))[...,0]/255.; img*=(.8+.2*np.clip((ndi.gaussian_filter(ao,2)-.35)/.5,0,1))[...,None]; l2=img@np.array([.3,.59,.11])/255; sk=(img[...,0]-img[...,2]>22)&(l2>.7); sk=ndi.gaussian_filter(sk*1.,1.2); img*=(1-(1-sk)*(1-np.where(l2>.5,(.5+(l2-.5)*.42)/np.maximum(l2,1e-3),1)))[...,None]
Image.fromarray(img.clip(0,255).astype('uint8')).save(D+'archer-f_col.png'); json.dump(dict(V=(V/1000).round(6).ravel().tolist(),N=nn.round(4).ravel().tolist(),U=uv.round(5).ravel().tolist(),I=T.ravel().tolist(),gone=np.where(gone)[0].tolist(),P=(P2/1000).round(6).ravel().tolist()),open(D+'fit.json','w'))
