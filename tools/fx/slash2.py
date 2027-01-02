# 기사 평타 시안 2, 빈자리: 칼이 지나간 띠의 공기가 비어 뒤의 그림이 안으로 빨려 드는 일그러짐. 굽는 것은 둘이다:
#  D = 얼마나 밀리는가(빨강 x, 초록 y, 파랑 어디에), L = 아주 옅은 그늘과 접힌 자리의 머리카락 같은 빛 (slash_blade.json에서)
import json,math,sys,pickle
import numpy as np
from PIL import Image
from slash import noise1,noise2,ss,path,BJ,CH
TAIL=9; X0,Y0,W,H=-140,-84,280,304; DM=44.   # DM: the farthest shift the map can say (source px)
DRAG=float(__import__('os').environ.get('DRAG','56')); GAIN=float(__import__('os').environ.get('GAIN','330'))
DIRS=[int(c) for c in __import__('os').environ.get('DIRS','01234567')]
def blur(a,s):
    n=int(s*3)+1; k=np.exp(-.5*(np.arange(-n,n+1)/s)**2); k/=k.sum(); p=np.pad(a,n,'edge')
    p=np.apply_along_axis(lambda v:np.convolve(v,k,'valid'),1,p) if 0 else sum(w*p[:,i:p.shape[1]-2*n+i] for i,w in enumerate(k)); return sum(w*p[i:p.shape[0]-2*n+i] for i,w in enumerate(k))
def splat(X,Y,val,S,J=((0,0,1.),(.35,.15,.6),(-.35,-.15,.6),(.12,-.4,.5),(-.12,.4,.5))):   # val: list of values; returns weight and means
    Ws,Hs=int(W*S),int(H*S); A=np.zeros((1+len(val),Ws*Hs))
    for ox,oy,w in J:
        xi=((X+ox*1.4-X0)*S).astype(int); yi=((Y+oy*1.4-Y0)*S).astype(int); q=(xi>=0)&(xi<Ws)&(yi>=0)&(yi<Hs); ix=yi[q]*Ws+xi[q]; A[0]+=np.bincount(ix,minlength=Ws*Hs)*w
        for i,v in enumerate(val): A[1+i]+=np.bincount(ix,v[q]*w,Ws*Hs)
    A=A.reshape(1+len(val),Hs,Ws)
    for ax in(1,2):
        for _ in range(3): A=(np.roll(A,1,ax)+2*A+np.roll(A,-1,ax))/4
    return A
def crop(o,thr):
    ys,xs=np.nonzero(thr); return None if len(xs)<20 else (max(0,xs.min()-2),min(o.shape[1],xs.max()+3),max(0,ys.min()-2),min(o.shape[0],ys.max()+3))
def bake(ch,seed=23,OD=.75,OL=1.25):
    B=BJ[ch]; A=CH[ch]['ka']['atk']; ms=A['ms']; F=np.array(B['f']); T=np.r_[0,np.cumsum(ms)]; h=A['hit']; s0=max(0,h-3); s1=h+2; tA=T[s0]-5; tB=T[s1]; L=tB-tA; LF=L*1.7; step=min(LF*.96,T[-1]-tB-6)/TAIL
    sp,cp=math.sin(B['p']),math.cos(B['p']); NT=900; tt=np.linspace(tA,tB,NT); V=path(F,ms,tt); d=V[:,3:]-V[:,:3]; V[:,3:]=V[:,:3]+d/np.linalg.norm(d,axis=1)[:,None]*B.get("len",55.5)
    v=np.r_[0,np.linalg.norm(np.diff(V[:,3:],axis=0),axis=1)]; v=np.convolve(np.pad(v,60,'edge'),np.ones(121)/121,'valid'); v=np.clip(v/np.percentile(v,80),0,1)**.8
    q=np.linspace(.10,1.24,170); S=np.r_[0,np.cumsum(np.linalg.norm(np.diff(V[:,3:],axis=0),axis=1))]; Q,I=np.meshgrid(q,np.arange(NT)); Lw=S[I]; vi=v[I]
    wide=noise2(Lw*.022,Q*1.5,seed,3); rip=noise2(Lw*.017+1.2*wide,Q*6.5,seed+1,2)-.5; hn=noise2(Lw*.05,Q*.8,seed+2,3); wob=(noise1(S*.045,seed+3,3)-.5)[I]; brk0=ss(.44,.60,hn)*(.35+.65*ss(.3,.6,noise2(Lw*.12,Q*.5,seed+6,2)))
    nows=[(f,T[f],T[f]) for f in range(s0+1,s1+1)]+[(s1+k,tB+k*step,tB) for k in range(1,TAIL+1)]; DC={}; LC={}
    for dr in DIRS:
        th=dr*math.pi/4; c,s=math.cos(th),math.sin(th); pr=lambda P:(P[:,0]*c+P[:,2]*s,-P[:,0]*s*sp-P[:,1]*cp+P[:,2]*c*sp,-P[:,0]*s+P[:,2]*c)
        rx,ry,rz=pr(V[:,:3]); tx,ty,tz=pr(V[:,3:]); px=rx[I]+(tx-rx)[I]*Q; py=ry[I]+(ty-ry)[I]*Q; pz=rz[I]+(tz-rz)[I]*Q; gx0=np.gradient(px,axis=0); gy0=np.gradient(py,axis=0); gl=np.hypot(gx0,gy0); gl=np.maximum(gl,np.percentile(gl,35)); gx0=gx0/gl; gy0=gy0/gl   # the way the blade goes, on the screen
        for n,now,hd in nows:
            on=(tt<=hd+.01)[I]; age=np.clip((now-tt)/LF,0,1)[I]; op=ss(0,.07,age); cl=ss(.30,.94,age+.34*(wide-.5)); hw=(.355+.12*wob)*(1-.93*cl)+.012; qc=.79+.06*cl+.05*wob
            u=(Q-qc)/hw; g=np.clip(1-u*u,0,1)**1.6; dep=op*(.72+.75*cl)*(1-ss(.90,1,age+.12*(wide-.5)))*(.25+.75*vi); Hf=dep*g*(1+.85*rip*(1-.6*cl))*(.30+.70*(1-cl))
            dg=DRAG*ss(0,.11,age)*np.exp(-2.7*age)*np.clip(1-u*u,0,1)*(.55+.45*vi)*vi*(1+.8*rip)*(1-cl)*.9
            a=splat(px[on],py[on],[Hf[on],(dg*gx0)[on],(dg*gy0)[on]],2.); ok=np.clip(a[0]/.06,0,1)/np.maximum(a[0],1e-9); tx_,ty_=blur(a[2]*ok,3.2),blur(a[3]*ok,3.2); h_=np.where(a[0]>1e-6,a[1]/np.maximum(a[0],1e-9),0)*np.clip(a[0]/.06,0,1); h_=blur(h_,3.3); h2=h_-.55*blur(h_,11.)
            gy,gx=np.gradient(h2); dx,dy=-gx*GAIN-tx_,-gy*GAIN-ty_; m=np.hypot(dx,dy); k=DM*.92*np.tanh(m/(DM*.92))/np.maximum(m,1e-6); dx*=k; dy*=k; m=np.hypot(dx,dy); cov=ss(.25,1.1,m)
            sz=(round(W*OD),round(H*OD)); z=[np.array(Image.fromarray(t.astype(np.float32)).resize(sz,Image.BOX if 0 else Image.BILINEAR)) for t in(dx,dy,cov)]
            o=np.dstack([128+z[0]/DM*127,128+z[1]/DM*127,z[2]*255]); o=np.clip(o,0,255).round().astype(np.uint8); o[o[...,2]<4]=(128,128,0); r=crop(o,o[...,2]>0)
            if r: DC[(dr,n)]=(o[r[2]:r[3],r[0]:r[1]],r[0]/OD+X0,r[2]/OD+Y0)
            # the fold: two hairs of light where the air bends most, broken, brighter as they run together and the gap shuts
            wd=.011+.012*(1-hw/.3); brk=brk0; hi=np.exp(-((u-.93)*hw/wd)**2)+.55*np.exp(-((u+.93)*hw/wd)**2); hi=hi*brk*op*(.25+.75*vi)*(.50+.55*cl)*(1-ss(.88,1,age))
            sh=.20*op*g*(1-ss(.55,.98,age))*(.3+.7*vi)*(.75+.9*rip); al=np.clip(hi+sh*(1-hi),0,.9); w=hi/np.maximum(al,1e-4); col=[(20+198*w),(27+201*w),(36+196*w)]
            for lay in(0,1):
                M=on&((pz>-5)==bool(lay))&(al>.004)
                if M.sum()<40: continue
                a=splat(px[M],py[M],[al[M]]+[al[M]*t[M] for t in col],3.,((0,0,1.),(.25,.1,.6),(-.25,-.1,.6),(.1,-.28,.5),(-.1,.28,.5))); w0=np.maximum(a[0],1e-9); aa=np.where(a[0]>1e-6,a[1]/w0,0)*np.clip(a[0]/.10,0,1); rgb=a[2:]/np.maximum(a[1],1e-9)
                im=np.dstack([np.clip(rgb.transpose(1,2,0),0,255)*aa[...,None],aa*255]).astype(np.float32); sz=(round(W*OL),round(H*OL)); c4=[np.array(Image.fromarray(im[...,t]).resize(sz,Image.LANCZOS)) for t in range(4)]; a8=c4[3]
                o=np.dstack([np.where(a8>1,c4[t]/np.maximum(a8,1e-6)*255,0) for t in range(3)]+[a8]); o=np.clip(o,0,255).round().astype(np.uint8); o[o[...,3]<3]=0; r=crop(o,o[...,3]>0)
                if r: LC[(dr,n,lay)]=(o[r[2]:r[3],r[0]:r[1]],r[0]/OL+X0,r[2]/OL+Y0)
    return LC,DC,s0+1,s1,float(tB),step
def ring(seed=4,N=8,R=46,OD=.75):   # the blow itself: an uneven ring in the air, torn open on one side, that runs out and sinks back
    out=[]; n=int(2*R*2); y,x=np.mgrid[0:n,0:n]/2.-R; rh=np.hypot(x,y*1.18); th=np.arctan2(y,x); nx=lambda f,s:noise2(f*(np.cos(th)+1)+3,f*(np.sin(th)+1)+7,s,3)
    for i in range(N):
        t=(i+.6)/N; r0=(6+27*(1-(1-t)**2.2))*(.72+.60*nx(1.6,seed)); wd=(4.2+3.5*t)*(.6+.9*nx(2.2,seed+1)); am=ss(.30,.60,nx(1.3,seed+2))*(1-t)**.9*1.25; h=am*np.exp(-((rh-r0)/wd)**2)-.5*(1-t)**2*np.exp(-(rh/(5+10*t))**2); h=blur(h,1.6); gy,gx=np.gradient(h)
        dx,dy=-gx*64,-gy*64; m=np.hypot(dx,dy); k=6*np.tanh(m/6)/np.maximum(m,1e-6); dx*=k; dy*=k; cov=ss(.25,1.1,np.hypot(dx,dy))*(1-ss(R*.86,R*.98,np.hypot(x,y))); s=(round(2*R*OD),)*2
        z=[np.array(Image.fromarray(q.astype(np.float32)).resize(s,Image.BILINEAR)) for q in(dx,dy,cov)]; o=np.clip(np.dstack([128+z[0]/DM*127,128+z[1]/DM*127,z[2]*255]),0,255).round().astype(np.uint8); o[o[...,2]<4]=(128,128,0); out.append(o)
    return out
if __name__=='__main__':
    ch=sys.argv[1]; r=bake(ch); pickle.dump(r,open('cells2_%s.pkl'%ch,'wb')); print(ch,len(r[0]),len(r[1]),r[2:],'L',sum(v[0].size for v in r[0].values())/1e6,'D',sum(v[0].size for v in r[1].values())/1e6)
