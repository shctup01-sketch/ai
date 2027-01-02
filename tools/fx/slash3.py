# 기사 평타 시안 3, 달군 쇠: 칼이 실제로 지나간 면을 달궈진 쇠로 굽는다. 칼끝은 희게, 뒤로 가며 주황에서 검붉게 식고, 쇠 비늘이 떨어지며 그을음으로 풀린다 (slash_blade.json에서; 그림은 모두 셈으로 만든 것)
import json,math,sys,pickle
import numpy as np
from PIL import Image
from slash import noise1,noise2,ss,path,BJ,CH
TAIL=8; X0,Y0,W,H=-124,-66,248,272
DIRS=[int(c) for c in __import__('os').environ.get('DIRS','01234567')]
RAMP=np.array([[0,20,15,14],[.13,50,18,11],[.28,118,28,10],[.44,188,58,16],[.61,232,116,38],[.78,250,186,100],[.90,255,232,178],[1,255,250,236]],float)
def heat(T): return np.stack([np.interp(T,RAMP[:,0],RAMP[:,i]) for i in(1,2,3)],-1)
def curl(x,y,seed,s):   # a swirl without sources: the heat carries the soot about, it does not blow it apart
    e=.35; n=lambda a,b:noise2(a,b,seed,3); a=(n(x*s,y*s+e)-n(x*s,y*s-e))/(2*e); b=-(n(x*s+e,y*s)-n(x*s-e,y*s))/(2*e); return a,b
def lay_(X,Y,a0,c0,soft,SS):   # the points of the sheet laid on the picture (colour already multiplied by how dense it is); soft: smoke, spread wider
    g=a0>.004
    if g.sum()<40: return None
    X=X[g]; Y=Y[g]; a0=a0[g]; c0=c0[g]; Ws,Hs=W*SS,H*SS; acc=np.zeros((5,Ws*Hs)); J=((0,0,1.),(.33,.12,.6),(-.33,-.12,.6),(.1,-.36,.5),(-.1,.36,.5))
    for ox,oy,w in J:
        xi=((X+ox*1.3*soft-X0)*SS).astype(int); yi=((Y+oy*1.3*soft-Y0)*SS).astype(int); q=(xi>=0)&(xi<Ws)&(yi>=0)&(yi<Hs); ix=yi[q]*Ws+xi[q]; a=a0[q]; ww=w*(.12+a*(1+c0[q][:,0]/255))
        acc[0]+=np.bincount(ix,ww,Ws*Hs); acc[1]+=np.bincount(ix,ww*a,Ws*Hs)
        for z in range(3): acc[2+z]+=np.bincount(ix,ww*a*c0[q][:,z],Ws*Hs)
    acc=acc.reshape(5,Hs,Ws)
    for ax in(1,2):
        for _ in range(2 if soft==1 else 14): acc=(np.roll(acc,1,ax)+2*acc+np.roll(acc,-1,ax))/4
    w=acc[0]; a=np.where(w>1e-6,acc[1]/np.maximum(w,1e-9),0)*np.clip(w/(.10 if soft==1 else .22),0,1); rgb=acc[2:]/np.maximum(acc[1],1e-9); return np.dstack([np.clip(rgb.transpose(1,2,0),0,255)*a[...,None],a*255]).astype(np.float32)
def bake(ch,seed=11,SS=3,OUT=1.25):
    B=BJ[ch]; A=CH[ch]['ka']['atk']; ms=A['ms']; F=np.array(B['f']); T=np.r_[0,np.cumsum(ms)]; h=A['hit']; s0=max(0,h-3); s1=h+2; tA=T[s0]-5; tB=T[s1]; L=tB-tA; LF=L*1.75; step=(LF*.94)/TAIL
    sp,cp=math.sin(B['p']),math.cos(B['p']); NT=1000; tt=np.linspace(tA,tB,NT); V=path(F,ms,tt); d=V[:,3:]-V[:,:3]; V[:,3:]=V[:,:3]+d/np.linalg.norm(d,axis=1)[:,None]*B.get("len",55.5)
    v=np.r_[0,np.linalg.norm(np.diff(V[:,3:],axis=0),axis=1)]; v=np.convolve(np.pad(v,60,'edge'),np.ones(121)/121,'valid'); v=np.clip(v/np.percentile(v,80),0,1)**.8
    q=np.linspace(.06,1.05,190); S=np.r_[0,np.cumsum(np.linalg.norm(np.diff(V[:,3:],axis=0),axis=1))]; Q,I=np.meshgrid(q,np.arange(NT)); Lw=S[I]; vi=v[I]
    wr=noise2(Lw*.018,Q*2.4,seed+9,3); st=.55*noise1(Q*23+5.5*wr,seed,2)+.45*noise1(Q*74+9*wr,seed+6,2); st=.5+(st-.5)*1.25; wide=noise2(Q*9+Lw*.015,Lw*.030,seed+1,4); fine=noise2(Q*70,Lw*.20,seed+2,3); flake=noise2(Q*38,Lw*.34,seed+3,2); pl=noise2(Lw*.055+1.5*wr,Q*10.5+2*wr,seed+12,2); pl2=noise2(Lw*.13+2*wr,Q*19,seed+13,2); seam=np.maximum(1-ss(0,.085,np.abs(pl-.5)),.75*(1-ss(0,.07,np.abs(pl2-.5)))); big=ss(.30,.62,noise2(Lw*.035,Q*5,seed+14,2))
    cx,cy=curl(Lw*.045,Q*2.6,seed+4,1.); cx2,cy2=curl(Lw*.12+5,Q*6.5,seed+5,1.)
    prof=ss(.10,.86,Q)**1.35; lip=ss(.945,.985,Q)*(1-ss(1.0,1.018,Q))*(.55+.9*ss(.30,.62,noise2(Lw*.06,Q*2,seed+7,3))); over=1-ss(1.0,1.035,Q)
    nows=[(f,T[f],T[f]) for f in range(s0+1,s1+1)]+[(s1+k,tB+k*step,tB) for k in range(1,TAIL+1)]; cells={}
    for dr in DIRS:
        th=dr*math.pi/4; c,s=math.cos(th),math.sin(th); pr=lambda P:(P[:,0]*c+P[:,2]*s,-P[:,0]*s*sp-P[:,1]*cp+P[:,2]*c*sp,-P[:,0]*s+P[:,2]*c)
        rx,ry,rz=pr(V[:,:3]); tx,ty,tz=pr(V[:,3:]); px0=rx[I]+(tx-rx)[I]*Q; py0=ry[I]+(ty-ry)[I]*Q; pz=rz[I]+(tz-rz)[I]*Q; gx=np.gradient(tx); gy=np.gradient(ty); gl=np.hypot(gx,gy); gl=np.maximum(gl,np.percentile(gl,40)); gx/=gl; gy/=gl
        for n,now,hd in nows:
            on=tt<=hd+.01; age=np.clip((now-tt)/LF,0,1)[I]; k=1-age
            w1=age**1.25; dr1=(1-np.exp(-3.2*age))*15*vi*(.3+.7*Q)*(.5+wide); px=px0+(cx*20+cx2*13)*w1+gx[I]*dr1; py=py0+(cy*15+cy2*11)*w1+gy[I]*dr1-(age**1.7)*19
            # how hot: the lip white, the body the orange of iron fresh from the fire, cooling fast at the thin end near the hilt
            hot=(.20+.44*prof+.44*lip+.16*ss(.84,1,k)*prof)*np.clip(k*1.16-.02,0,1)**(1.45-.35*prof)*(.72+.95*(st-.45)+.45*(wide-.5))*(.35+.65*vi)
            hot=np.clip(hot+lip*ss(.72,1,k)*.5*vi,0,1.02)
            crust=ss(.05,.34,age+.16*(big-.5)+.10*(1-Q))*(1-.55*lip); hot=hot*(1-crust*(1-seam)*(.62+.30*big))+crust*seam*(.10+.30*k)*k*vi
            # the sheet breaks along the seams into plates and scales as it cools
            er=ss(age*1.25-.30,age*1.25-.02,.10+.52*big*(.5+.5*Q)+.26*(1-seam)+.26*wide+.10*lip-.10*fine)
            af=prof*over*np.clip(.40+1.35*(st-.43)+.45*(fine-.5)+.25*crust,0,1)*er*np.maximum(ss(.02,.20,hot),.86*crust)*vi; af=np.clip(af*1.15+lip*ss(.45,1,k)*.75*vi*over,0,.97)
            cind=(flake>.70)&(age>.10)&(Q>.34)&(Q<1.01); ck=np.clip(1.25-age*1.28-.25*fine,0,1)*vi*cind; hot=np.where(ck>.12,np.maximum(hot,.30+.50*ck),hot); af=np.where(ck>.12,np.maximum(af,np.clip(ck*1.3,0,.95)*ss(.70,.76,flake)),af)
            sm=ss(.08,.36,age)*(1-ss(.50,1,age))*prof**.6*over*ss(.26,.62,wide)*.95*(.45+.55*vi)
            cf=heat(np.clip(hot,0,1)); cs=np.stack([54+22*wide,47+18*wide,43+16*wide],-1)+heat(np.clip(hot*.55,0,1))*.12; sx_=px+(cx*16)*age; sy_=py-age**1.5*12
            for lay in(0,1):
                M=on[I]&((pz>-5)==bool(lay)); ps=lay_(px[M],py[M],af[M],cf[M],1,SS); pm=lay_(sx_[M],sy_[M],sm[M],cs[M],3,SS) if sm[M].max(initial=0)>.01 else None
                if ps is None and pm is None: continue
                im=ps if pm is None else pm if ps is None else ps+pm*(1-ps[...,3:]/255)
                sz=(round(W*OUT),round(H*OUT)); ch4=[np.array(Image.fromarray(im[...,z]).resize(sz,Image.LANCZOS)) for z in range(4)]; a8=ch4[3]; o=np.dstack([np.where(a8>1,ch4[z]/np.maximum(a8,1e-6)*255,0) for z in range(3)]+[a8]); o=np.clip(o,0,255).round().astype(np.uint8); o[o[...,3]<4]=0
                ys,xs=np.nonzero(o[...,3])
                if len(xs)<20: continue
                x0,x1,y0,y1=xs.min(),xs.max()+1,ys.min(),ys.max()+1; cells[(dr,n,lay)]=(o[y0:y1,x0:x1],x0/OUT+X0,y0/OUT+Y0)
    return cells,s0+1,s1,float(tB),step
if __name__=='__main__':
    ch=sys.argv[1]; r=bake(ch); pickle.dump(r,open('cells3_%s.pkl'%ch,'wb')); C=r[0]; print(ch,len(C),'칸',round(sum(v[0].shape[0]*v[0].shape[1] for v in C.values())*4/1e6,1),'MB',r[1:])
