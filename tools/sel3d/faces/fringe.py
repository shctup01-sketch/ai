# the male knight's fringe: python3 fringe.py (after faces.py; FACES: its folder, SKIN: folder of skin.py, OUT: where the new <id>_c.png goes)
# The model's picture runs skin colour into the tips of the hair over the left of the picture, and a smeared old brow showed beside the painted one: strands become hair to the tip, and the skin and brow between them take the painted face, like the other side.
# strand or skin: how far a triangle stands out from the same place on the other, bare side of the face
import os,sys,json,numpy as np; F=os.environ['FACES']+'/'; os.environ['RANGER']=os.environ['FACES']; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))+'/../ranger')
from PIL import Image,ImageDraw; from scipy import ndimage as ndi; from ras import load
id='knight-m'; W=150.; z=np.load(F+id+'.npz'); c=z['c']; t=z['t']; D=z['z']*1000; cy=float(z['cy']); m=load(id); P=m['P'].reshape(-1,3); I=m['I'].reshape(-1,3); H=m['H']; U=m['U'].reshape(-1,2)
kk=np.where(H[I].mean(1)>.4)[0]; t=np.where(t>=0,kk[np.maximum(t,0)],-1); v=t>=0; Q=json.load(open(F+id+'_face.json')); yl,xl=np.mgrid[0:1000,0:1000]; X=(xl+.5)*W/1000-W/2; Y=W/2-(yl+.5)*W/1000
ix=(999-xl-4).clip(0,999); mir=np.where(v[yl,ix],D[yl,ix],np.nan); up=D-mir+.044*X; n=np.bincount(t[v],minlength=len(I)); ms=lambda a:np.bincount(t[v],np.nan_to_num(a,nan=99)[v],minlength=len(I))/np.maximum(n,1)
h=ms(up); cx=ms(X); yy=ms(Y); A=P[I]; fn=np.cross(A[:,1]-A[:,0],A[:,2]-A[:,0]); fn/=np.maximum(np.linalg.norm(fn,axis=1),1e-12)[:,None]
have=np.zeros(len(I),bool); have[Q['tri']]=True; zone=(n>0)&(cx<4)&(cx>-49)&(yy>-14)&(yy<30)&(fn[:,2]>.05)&~have
if 'look' in sys.argv:
    im=c.copy()
    for a,col in ((have,(0,255,0)),(zone&(h<2),(255,60,60)),(zone&(h>=2)&(h<4),(255,220,0)),(zone&(h>=4)&(h<50),(60,120,255))): k=v&a[np.maximum(t,0)]; im[k]=im[k]*.5+np.array(col)*.5
    e=(np.diff(t,axis=0,prepend=t[:1])!=0)|(np.diff(t,axis=1,prepend=t[:,:1])!=0); im[e]*=.5; Image.fromarray(np.hstack([im[280:620,140:540],c[280:620,140:540]]).clip(0,255).astype('uint8')).resize((2000,850),3).save(F+'fringe.png'); print(U.shape,U.min(0),U.max(0)); sys.exit()
# chips of the painted face that lie up in the hair go back to the hair; low skin beside the outer corner of the eye goes to the face
chip=have&(n>0)&(cx<4)&(yy>14)&(h>=4)&(h<50); skin=zone&(h<4)&(yy<1)&(cx<-38); nose=(n>0)&~have&(np.abs(cx)<13)&(yy<-34)&(yy>-54); face=(have&~chip)|skin|nose   # nose: two odd chips by the nostrils
# the chin: the picture ends 75 mm under the middle, just below the lip; its last row goes on to the point of the chin and the jaw, so that no edge crosses it
from ras import samp; ct=A.mean(1); yc=(ct[:,1]-cy)*1000; uc=U[I].mean(1); q=samp(m['img'],uc[:,0],uc[:,1]); sk=(q@[.3,.59,.11]>110)&(q[:,0]-q[:,2]>8)&(q[:,0]-q[:,2]<100); zc=ct[:,2]*1000; jaw=sk&~face&(H[I].mean(1)>.15)&(yc<-62)&(yc>-112)&(np.abs(ct[:,0]*1000)<52)&(fn[:,2]>-.25)&(zc>np.where(yc<-78,34,15)); face|=jaw   # 34: in front of the throat
hair=(H[I].mean(1)>.4)&(n>0)&(np.abs(cx)<57)&(yy>-14)&(yy<62)&(fn[:,2]>.0)&~face
C=Image.open(os.environ['SKIN']+'/'+id+'_c.png').convert('RGB'); a=np.asarray(C,float).copy(); w_,h_=C.size
def ras(T):
    i=Image.new('L',(w_,h_)); d=ImageDraw.Draw(i)
    for q in T: d.polygon([((u%1)*w_,(v_%1)*h_) for u,v_ in U[I[q]]],fill=1,outline=1)
    return np.asarray(i)>0
R=ras(np.where(hair)[0]); O=ras(np.where(~hair&~face)[0]); R=R|(ndi.binary_dilation(R,iterations=4)&~O)
lum=a@[.3,.59,.11]; r_b=a[...,0]-a[...,2]; dark=R&(lum<72); base=np.median(a[dark],0); soft=ndi.gaussian_filter(lum,6); rng=np.random.default_rng(3); fib=ndi.gaussian_filter(rng.standard_normal(lum.shape),1.2); fib/=fib.std()
k=np.clip((lum-62)/34,0,1)*R; k=k*k*(3-2*k); new=base*(1.02+.07*fib+np.clip((lum-soft)/160,-.25,.25))[...,None]; a=a*(1-k[...,None])+new*k[...,None]
Image.fromarray(a.clip(0,255).astype('uint8')).save(os.environ['OUT']+'/'+id+'_c.png'); print('hair',hair.sum(),'chips',chip.sum(),'to the face',skin.sum(),nose.sum(),jaw.sum(),'texels',int((k>.3).sum()),'hair colour',base,C.size)
old=np.array(Q['tri']); NO=np.array(Q['n']).reshape(-1,3); TT=np.array(Q['T']).reshape(-1,3); nm={int(v_):NO[q] for v_,q in zip(I[old].ravel(),TT.ravel())}; pl={tuple(np.round(P[v_]*2e4).astype(int)):x for v_,x in nm.items()}
T=np.where(face)[0]; vi=np.unique(I[T]); _,g=np.unique(np.round(P*2e4).astype(np.int64),axis=0,return_inverse=True); g=g.ravel(); fa=np.zeros((g.max()+1,3)); [np.add.at(fa,g[I[T][:,j]],fn[T]) for j in range(3)]
for _ in range(3): fa/=np.maximum(np.linalg.norm(fa,axis=1,keepdims=True),1e-9); o=fa*1.2; [np.add.at(o,g[I[T][:,x]],fa[g[I[T][:,y]]]*.5) for x,y in ((0,1),(1,2),(2,0),(1,0),(2,1),(0,2))]; fa=o
fa/=np.maximum(np.linalg.norm(fa,axis=1,keepdims=True),1e-9); fa=fa[g]
nr=np.array([pl.get(tuple(np.round(P[v_]*2e4).astype(int)),fa[v_]) for v_ in vi]); uv=np.stack([(P[vi,0]*1000+W/2)/W,(W/2-(P[vi,1]-cy)*1000)/W],1); uv[:,1]=np.minimum(uv[:,1],.988); lowv=(P[vi,1]-cy)*1000<-70; nr[lowv]=fa[vi][lowv]
json.dump(dict(tri=T.tolist(),T=np.searchsorted(vi,I[T]).ravel().tolist(),p=P[vi].astype(float).round(9).ravel().tolist(),uv=uv.round(5).ravel().tolist(),n=nr.round(4).ravel().tolist()),open(os.environ['OUT']+'/'+id+'_face.json','w'))
