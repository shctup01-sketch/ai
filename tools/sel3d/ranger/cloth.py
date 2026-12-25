# the ranger's cloth, cleaned by where it lies on the body, not by where it lies in the picture (which is cut into thousands of pieces)
# RANGER/archer-f.json, <colour png> <orm png> -> cloth_c.png (2048), cloth_n.json: soft normals of cloth, one for every point
import sys, os, json; from ras import *; from scipy import ndimage as ndi; from scipy.spatial import cKDTree
src,orm=sys.argv[1:3]; N=2048; m=load('archer-f'); P=m['P'].reshape(-1,3)*1000; U=m['U'].reshape(-1,2)%1; I=m['I'].reshape(-1,3)
C=np.asarray(Image.open(src).convert('RGB').resize((N,N),Image.BICUBIC),float); O=np.asarray(Image.open(orm).convert('RGB').resize((N,N),Image.BILINEAR),float)
A=P[I]; fn=np.cross(A[:,1]-A[:,0],A[:,2]-A[:,0]); ar=np.linalg.norm(fn,axis=1); fn/=np.maximum(ar,1e-9)[:,None]
tid=np.full((N,N),-1); pos=np.zeros((N,N,3),np.float32); T=U[I]*N
for t in range(len(I)):
    x=T[t,:,0]; y=T[t,:,1]
    if np.ptp(x)>N/2 or np.ptp(y)>N/2: continue
    x0,x1=max(0,int(x.min())-1),min(N-1,int(x.max())+1); y0,y1=max(0,int(y.min())-1),min(N-1,int(y.max())+1); d=(y[1]-y[2])*(x[0]-x[2])+(x[2]-x[1])*(y[0]-y[2])
    if abs(d)<1e-9: continue
    gx,gy=np.meshgrid(np.arange(x0,x1+1)+.5,np.arange(y0,y1+1)+.5); a=((y[1]-y[2])*(gx-x[2])+(x[2]-x[1])*(gy-y[2]))/d; b=((y[2]-y[0])*(gx-x[2])+(x[0]-x[2])*(gy-y[2]))/d; c=1-a-b; e=.75/max(np.sqrt(abs(d)),1); k=(a>=-e)&(b>=-e)&(c>=-e)
    s=tid[y0:y1+1,x0:x1+1]; k&=(s<0)|((a>=0)&(b>=0)&(c>=0)); s[k]=t; pos[y0:y1+1,x0:x1+1][k]=(a[...,None]*A[t,0]+b[...,None]*A[t,1]+c[...,None]*A[t,2])[k]
cov=tid>=0; print('covered',cov.mean().round(3)); q=np.where(cov.ravel())[0]; p=pos.reshape(-1,3)[q]; n=fn[tid.ravel()[q]]; c=C.reshape(-1,3)[q]; o=O.reshape(-1,3)[q]
r,g,b=c.T; L=.3*r+.59*g+.11*b; sat=(r-np.minimum(g,b))/np.maximum(r,1); head=m['head']; 
rng0=np.random.default_rng(1); hd=m['H'][I[tid.ravel()[q]]].mean(1)
red=(sat>.30)&(r-g>14)&(b>g*.82)&(hd<.9)|(sat>.55)&(b>g*.82); skin=(r>196)&(r-b>22)&(r-b<80)&(g>140); red&=~skin; metal=o[:,2]>110
white=~red&~skin&~metal&(L>104)&(sat<.22); leather=~red&~white&~skin&~metal&(L<=104)&(hd<.6)
# what is too pale to tell goes with what lies about it (within 14 mm, facing the same way)
G=np.hstack([p,n*18]); si=np.where((red|white|leather))[0]; si=rng0.choice(si,90000,replace=False); tv=cKDTree(G[si]); am=np.where(~skin&~metal&(hd<.6))[0]; gk=np.round(G[am]/3).astype(np.int32); uq,iv=np.unique(gk,axis=0,return_inverse=True); iv=iv.ravel(); _,jv=tv.query(uq*3.,k=40); fr=lambda c_:c_[si][jv].mean(1)[iv]; fR,fW,fL=fr(red),fr(white),fr(leather)
pale=(L[am]>62)&~red[am]; arm=np.abs(p[am,0])>230; toL=arm&(fL>.5)&(sat[am]<.4)&(pale|leather[am]); toR=~toL&(fR>.5)&(sat[am]>.10)&~leather[am]; toW=~toL&~toR&~leather[am]&~red[am]&(L[am]>104)
for k_ in (red,white,leather): pass
red[am[toR]]=True; white[am[toR]]=False; leather[am[toL]]=True; white[am[toL]]=False; white[am[toW]]=True; print('given to leather, red, white',toL.sum(),toR.sum(),toW.sum())
print({k:int(v.sum()) for k,v in dict(red=red,white=white,leather=leather,skin=skin,metal=metal).items()}, 'red',np.median(c[red],0).round(),'white',np.median(c[white],0).round(),'leather',np.median(c[leather],0).round())
rng=np.random.default_rng(3); out=c.copy()
def local(sel,rad,qt,k=48,w=70.):   # the colour of the same cloth round about: a low-ish quantile by lightness of what faces the same way
    ix=np.where(sel)[0]; s=ix if len(ix)<60000 else rng.choice(ix,60000,replace=False); F=np.hstack([p[s],n[s]*w*.25]); t=cKDTree(F); 
    g_=np.round(np.hstack([p[ix]/6,n[ix]*3])).astype(np.int32); u,inv=np.unique(g_,axis=0,return_inverse=True); inv=inv.ravel(); cn=np.maximum(np.bincount(inv),1); ctr=np.stack([np.bincount(inv,np.hstack([p[ix],n[ix]*w*.25])[:,j]) / cn for j in range(6)],1)
    _,j=t.query(ctr,k=k); cc=c[s][j]; ll=L[s][j]; od=np.argsort(ll,1); a,z=int(k*qt[0]),int(k*qt[1]); sl=np.take_along_axis(cc,od[:,a:z,None],1).mean(1)
    _,jj=cKDTree(ctr).query(ctr,k=10,distance_upper_bound=rad); ok=jj<len(ctr); e=np.where(ok,jj,0); sl=(sl[e]*ok[...,None]).sum(1)/ok.sum(1,keepdims=True); return ix,sl[inv]
W=np.array([.3,.59,.11])
for name,sel,qt,rad,keepL,kc in (('red',red,(.1,.5),45,.34,.12),('white',white,(.35,.8),40,.5,.2),('leather',leather,(.2,.65),35,.42,.3)):
    ix,sl=local(sel,rad,qt); l0=sl@W; dl=L[ix]-l0; kl=np.where((name!='leather')|(np.abs(p[ix,0])>230),keepL,.85); dl=np.where(dl>0,kl*dl/(1+dl*(1-kl)/45),.8*dl); hue=c[ix]-L[ix][:,None]; h0=sl-l0[:,None]; new=(sl*((l0+dl)/np.maximum(l0,1))[:,None])*(1-kc)+(L[ix]*0+l0+dl)[:,None]*kc+hue*kc; out[ix]=new
# a light weave / grain that lies in the cloth, not in the picture: threads 1.1 mm apart
a=np.abs(n); ax=np.argmax(a,1); u=np.where(ax==0,p[:,2],p[:,0]); v=np.where(ax==1,p[:,2],p[:,1]); cl=red|white; th=2*np.pi/2.6; wv=(np.sin(u*th)*np.sign(np.sin(v*th))+np.sin(v*th)*.8)*.5; vg=rng.standard_normal((70,120,50)); vol=lambda s,o_=0:ndi.map_coordinates(ndi.zoom(vg,1),(p/s+o_).T%np.array([[69],[119],[49]]),order=1,mode='wrap')
gr=vol(9.)*.5+vol(23.,7)*.5; out[cl]*=(1+.035*wv[cl]+.05*gr[cl])[:,None]; gl=vol(2.6)*.6+vol(7.,3)*.6; out[leather]*=(1+.07*gl[leather])[:,None]
R=C.copy().reshape(-1,3); R[q]=out; R=R.reshape(N,N,3); j=ndi.distance_transform_edt(~cov,return_distances=False,return_indices=True); R=R[j[0],j[1]]   # nothing foreign beside a piece: no pale lines where pieces meet
Image.fromarray(R.clip(0,255).astype('uint8')).save(D+'cloth_c.png')
# soft normals: every place looks 16 mm about and takes the mean of what faces much the same way
tc=np.zeros(len(I)); cnt=np.maximum(np.bincount(tid[cov],minlength=len(I)),1); cs=np.bincount(tid.ravel()[q],(red|white|leather)*1.,minlength=len(I))/cnt; ce=A.mean(1); cl=cs>.5; kt=cKDTree(ce); key=np.round(P*20).astype(np.int64); _,pl=np.unique(key,axis=0,return_inverse=True); pl=pl.ravel()
vn=m['N'].reshape(-1,3).copy(); fo=np.zeros((len(P),3)); 
for k in range(3): np.add.at(fo,I[:,k],fn*ar[:,None])
fo/=np.maximum(np.linalg.norm(fo,axis=1,keepdims=True),1e-9); isc=np.zeros(len(P),bool); isc[I[cl].ravel()]=True; hv=m['H']; isc&=hv<.75
idx=np.where(isc)[0]; new=fo.copy(); RR=16.
for s in range(0,len(idx),4000):
    v=idx[s:s+4000]; d,jj=kt.query(P[v],k=160,distance_upper_bound=RR*1.6); ok=jj<len(ce); e=np.where(ok,jj,0); w=np.exp(-(np.where(ok,d,99)/RR)**2*2)*ar[e]*ok; cur=fo[v]
    for it in range(3): dt=np.einsum('ijk,ik->ij',fn[e],cur); ww=w*np.clip((dt-.25)/.45,0,1); a_=(fn[e]*ww[...,None]).sum(1); l=np.linalg.norm(a_,axis=1); cur=np.where((l>1e-6)[:,None],a_/np.maximum(l,1e-9)[:,None],cur)
    new[v]=cur
json.dump(dict(i=idx.tolist(),n=new[idx].round(4).ravel().tolist()),open(D+'cloth_n.json','w')); print('normals',len(idx),'of',len(P))
