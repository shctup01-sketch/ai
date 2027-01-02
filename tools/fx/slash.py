# 기사 평타의 칼 자국: 칼이 실제로 지나간 면을 그림으로 굽는다 (slash_blade.json에서)
import json,math,sys
import numpy as np
from PIL import Image
R='../../rpg/'; BJ=json.load(open('slash_blade.json')); CH=json.load(open(R+'chars/chars.json',encoding='utf-8'))
def noise1(x,seed,oct=3):
    rng=np.random.default_rng(seed); o=0; a=1; s=0
    for k in range(oct):
        g=rng.random(4096); i=np.floor(x).astype(int); f=x-i; f=f*f*(3-2*f); o=o+a*(g[i%4096]*(1-f)+g[(i+1)%4096]*f); s+=a; a*=.55; x=x*2.07+17.3
    return o/s
def noise2(x,y,seed,oct=3):
    rng=np.random.default_rng(seed); o=0;a=1;s=0
    for k in range(oct):
        g=rng.random((256,256)); i=np.floor(x).astype(int); j=np.floor(y).astype(int); f=x-i; h=y-j; f=f*f*(3-2*f); h=h*h*(3-2*h)
        v=(g[j%256,i%256]*(1-f)+g[j%256,(i+1)%256]*f)*(1-h)+(g[(j+1)%256,i%256]*(1-f)+g[(j+1)%256,(i+1)%256]*f)*h
        o=o+a*v; s+=a; a*=.55; x=x*2.07+9.1; y=y*2.03+4.7
    return o/s
ss=lambda a,b,x: (lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
def path(F,ms,t):
    T=np.r_[0,np.cumsum(ms)]; n=len(F); i=np.clip(np.searchsorted(T,t,'right')-1,0,n-1); u=np.clip((t-T[i])/np.array(ms)[i],0,1)[:,None]; p,q,r,s=F[np.maximum(0,i-1)],F[i],F[np.minimum(n-1,i+1)],F[np.minimum(n-1,i+2)]
    return .5*(2*q+(r-p)*u+(2*p-5*q+4*r-s)*u*u+(3*q-p-3*r+s)*u**3)
SS=3; OUT=float(sys.argv[2]) if len(sys.argv)>2 else 1.25; X0,Y0,W,H=-112,-42,224,240
def bake(ch,seed=5):
    B=BJ[ch]; A=CH[ch]['ka']['atk']; ms=A['ms']; F=np.array(B['f']); T=np.r_[0,np.cumsum(ms)]; h=A['hit']; s0=max(0,h-3); s1=h+2; tA=T[s0]-5; tB=T[s1]; L=(tB-tA)*1.0; sp,cp=math.sin(B['p']),math.cos(B['p'])
    tt=np.linspace(tA,tB,900); V=path(F,ms,tt); d=V[:,3:]-V[:,:3]; V[:,3:]=V[:,:3]+d/np.linalg.norm(d,axis=1)[:,None]*B.get("len",55.5)
    v=np.r_[0,np.linalg.norm(np.diff(V[:,3:],axis=0),axis=1)]; v=np.convolve(np.pad(v,45,'edge'),np.ones(91)/91,'valid'); v=np.clip(v/np.percentile(v,80),0,1)**.8
    qn=150; q=np.linspace(.16,1.012,qn); S=np.r_[0,np.cumsum(np.linalg.norm(np.diff(V[:,3:],axis=0),axis=1))]   # 칼끝이 간 길이
    Q,I=np.meshgrid(q,np.arange(len(tt))); Lw=S[I]
    st=noise1(Q*46,seed,3); wi=noise2(Q*15+Lw*.012,Lw*.022,seed+1,3); fine=noise1(Q*120,seed+2,2)
    nows=[(f,T[f],T[f]) for f in range(s0+1,s1+1)]+[(s1+k,tB+k*L*.2,tB) for k in range(1,5)]
    cells={}
    for dr in range(8):
        th=dr*math.pi/4; c,s=math.cos(th),math.sin(th); pr=lambda P:(P[:,0]*c+P[:,2]*s,-P[:,0]*s*sp-P[:,1]*cp+P[:,2]*c*sp,-P[:,0]*s+P[:,2]*c)
        rx,ry,rz=pr(V[:,:3]); tx,ty,tz=pr(V[:,3:]); px=rx[I]+(tx-rx)[I]*Q; py=ry[I]+(ty-ry)[I]*Q; pz=rz[I]+(tz-rz)[I]*Q
        for n,now,hd in nows:
            on=tt<=hd+.01; age=np.clip((now-tt)/L,0,1)[I]; k=1-age
            prof=ss(.18,.95,Q)**1.5*(1-ss(.992,1.012,Q)); body=prof*(.5+.75*(st-.35)+.35*(fine-.5)); body=np.clip(body,0,1)*v[I]
            er=ss(age*1.05-.28,age*1.05+.22,.25+.75*wi*(.45+.55*Q)+.18*(Q>.93)); al=body*er*k**.75*.86
            edge=ss(.93,.985,Q)*(1-ss(.994,1.012,Q))*ss(.28,1,k)*v[I]; al=np.clip(al+edge*.55,0,.95)
            lum=np.clip(.30+.45*prof+.35*(st-.45)+.25*k+.45*edge,0,1)
            col=np.stack([70+182*lum,75+176*lum,82+166*lum],-1); warm=edge*ss(.55,1,k); col+=np.stack([10*warm,-2*warm,-26*warm],-1); col=np.clip(col,0,255)
            for lay in(0,1):
                m=on[I]&((pz>-5)==bool(lay))&(al>.004)
                if m.sum()<40: continue
                Ws,Hs=W*SS,H*SS; acc=np.zeros((5,Ws*Hs))
                for ox,oy,w in((0,0,1.),(.33,.12,.6),(-.33,-.12,.6),(.1,-.36,.5),(-.1,.36,.5)):
                    xi=((px[m]+ox*1.3-X0)*SS).astype(int); yi=((py[m]+oy*1.3-Y0)*SS).astype(int); g=(xi>=0)&(xi<Ws)&(yi>=0)&(yi<Hs); ix=yi[g]*Ws+xi[g]; a=al[m][g]; ww=w*(.15+a)
                    acc[0]+=np.bincount(ix,ww,Ws*Hs); acc[1]+=np.bincount(ix,ww*a,Ws*Hs)
                    for z in range(3): acc[2+z]+=np.bincount(ix,ww*a*col[m][g][:,z],Ws*Hs)
                acc=acc.reshape(5,Hs,Ws)
                for ax in(1,2):   # 빈틈을 메운다
                    for _ in range(2): acc=(np.roll(acc,1,ax)+2*acc+np.roll(acc,-1,ax))/4
                w=acc[0]; a=np.where(w>1e-6,acc[1]/np.maximum(w,1e-9),0)*np.clip(w/.10,0,1); rgb=acc[2:]/np.maximum(acc[1],1e-9)
                im=np.dstack([np.clip(rgb.transpose(1,2,0),0,255)*a[...,None],a*255]).astype(np.float32)   # 곱해 둔 색으로 줄인다
                sz=(round(W*OUT),round(H*OUT)); ch4=[np.array(Image.fromarray(im[...,z]).resize(sz,Image.BOX if SS/OUT>2 else Image.LANCZOS)) for z in range(4)]; a8=ch4[3]
                o=np.dstack([np.where(a8>1,ch4[z]/np.maximum(a8,1e-6)*255,0) for z in range(3)]+[a8]); o=np.clip(o,0,255).round().astype(np.uint8); o[o[...,3]<3]=0
                ys,xs=np.nonzero(o[...,3]); 
                if len(xs)<20: continue
                x0,x1,y0,y1=xs.min(),xs.max()+1,ys.min(),ys.max()+1; cells[(dr,n,lay)]=(o[y0:y1,x0:x1],x0/OUT+X0,y0/OUT+Y0)
    return cells,s0+1,s1
if __name__=='__main__':
    import pickle; ch=sys.argv[1]; c,a,b=bake(ch); pickle.dump((c,a,b),open('cells_%s.pkl'%ch,'wb')); n=sum(v[0].shape[0]*v[0].shape[1] for v in c.values()); print(ch,len(c),'칸',round(n*4/1e6,1),'MB',a,b)
