# the smooth face of the mage (our own model) as a height field, fitted to the ranger: mask.npz
from ras import *
from scipy import ndimage as ndi
N=280; HF=.07   # half a millimetre a pixel
def field(id,cy,flt):
    m=load(id); P=m['P'].reshape(-1,3); I=m['I'].reshape(-1,3); H=m['H']; k=(H[I].mean(1)>.4)&(P[I][:,:,2].mean(1)>-.03); a=dict(m); a['I']=I[k]; c,z,t=front(a,0,cy,HF,N); return c,z,t,a
MY=1.548-1.566   # eyes on eyes
def hairy(c): r,g,b=c[...,0],c[...,1],c[...,2]; return (r<165)|(r-b>95)|(b>r+4)
cm,zm,tm,_=field('mage-f',1.555+MY,0); ca,za,ta,A=field('archer-f',1.555,0)
yy,xx=np.mgrid[0:N,0:N]; X=(xx+.5-N/2)/N*2*HF*1000; Y=((N/2-yy-.5)/N*2*HF+1.555)*1000   # mm
eye=lambda s:(np.abs(X-s*32)<17)&(np.abs(Y-1566)<9.5); mouth=(np.abs(X)<20)&(np.abs(Y-1511)<8); keep=eye(1)|eye(-1)|mouth
h=ndi.binary_dilation(hairy(cm)&~keep,iterations=4)|(tm<0); oval=(X/54)**2+((Y-1556)/(np.where(Y>1556,66,71)))**2<1
ok=oval&~h; Z=zm*1000; Z=np.where(ok,Z,np.nan)
b=Z[:,::-1]; Z=np.where(np.isnan(Z),b,np.where(np.isnan(b),Z,(Z+b)/2)); ok=~np.isnan(Z)
# what the hair hid: a smooth surface through the rest
q=ok; T=lambda x,y:np.stack([(x/50)**i*((y-1556)/50)**j for i in (0,2,4,6) for j in range(0,6) if i+j<=7],-1); K,*_=np.linalg.lstsq(T(X[q],Y[q]),Z[q],rcond=None); F=T(X,Y)@K; d=np.where(ok,Z-F,0); w=ok*1.; d=ndi.gaussian_filter(d,9)/np.maximum(ndi.gaussian_filter(w,9),1e-3); far=np.clip(ndi.distance_transform_edt(~ok)/40,0,1); G=np.where(ok,Z,F+d*(1-far))
e=ndi.gaussian_filter(ndi.binary_erosion(ok,iterations=5)*1.,2.5); G=ndi.gaussian_filter(G,.9)*e+ndi.gaussian_filter(G,3)*(1-e)
print('hidden share',(oval&~ok).mean()/oval.mean()); ha=hairy(ca)&~keep; s=oval&~ha&(ta>=0)&ok&(np.abs(X)<40); D=za*1000-G; dz=np.median(D[s]); print('dz',dz,'spread',np.percentile(D[s]-dz,[5,25,50,75,95]).round(1))
np.savez(D_:=DIR+'mask.npz',G=G+dz,X=X,Y=Y,za=za*1000,ta=ta,ca=ca,cm=cm,oval=oval)
def sh(Z): gy,gx=np.gradient(ndi.gaussian_filter(Z,.6),.5); n=np.dstack([-gx,gy,np.ones_like(Z)]); n/=np.linalg.norm(n,axis=2,keepdims=True); return np.repeat((np.clip(n@np.array([.45,.4,.8]),0,1)*230)[...,None],3,2)
Image.fromarray(np.hstack([ca,cm,sh(np.where(ta<0,0,za*1000)),sh(G+dz)*oval[...,None]]).clip(0,255).astype('uint8')).resize((2240,560)).save(DIR+'look.png')
