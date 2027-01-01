# 눈보라 그림: 구름 같던 눈을 풀 사이에 내려앉은 눈으로, 얼음 기둥은 덜 파랗고 속이 비치게. python bliz.py <옛 bliz.webp> <나올 것>
import sys,numpy as np
from PIL import Image
a=np.asarray(Image.open(sys.argv[1]).convert('RGBA')).astype(np.float32)/255; a=a.copy()
def gf(x,sx,sy=None):
    for ax,s in ((1,sx),(0,sy or sx)):
        r=max(1,int(3*s+.5)); k=np.exp(-.5*(np.arange(-r,r+1)/s)**2); k/=k.sum(); x=np.apply_along_axis(lambda v:np.convolve(np.pad(v,r,'wrap'),k,'valid'),ax,x)
    return x
def nz(q,h,w,*L): o=sum((lambda b:b/b.std()*k)(gf(q.normal(size=(h,w)),s,s*.524)) for s,k in L); return o/o.std()
sm=lambda p,q,x:(lambda t:t*t*(3-2*t))(np.clip((x-p)/(q-p),0,1))
# 얼음: 밝기 대비는 그대로, 파란 물을 빼고 그늘은 깊게
c=a[:400,:,:3]; L=c@np.array([.3,.59,.11],np.float32); t=np.stack([L*.80+.00,L*.92+.01,L*1.02+.02],-1); m=c*.38+t*.62; m=np.clip((m-.5)*1.06+.47,0,1); w=(L>.86)[...,None]; m=np.where(w,np.minimum(m,[.84,.89,.93]),m); a[:400,:,:3]=m; a[:400,:,3]*=np.clip(.80+.25*L,0,1)
W,H=336,176
for i in range(3):
    q=np.random.RandomState(40+i); yy,xx=np.mgrid[0:H,0:W].astype(np.float32); X=(xx-W/2)/(W/2); Y=(yy-H/2)/(H/2); r=np.hypot(X,Y)
    big=nz(q,H,W,(30,1),(13,.7),(6,.35)); hgt=nz(q,H,W,(12,1),(5,.55),(2.2,.28)); gr=nz(q,H,W,(.8,1))
    cov=sm(-.55,1.0,big+.78-2.1*np.clip(r-.45,0,1)**1.1*2.0+gr*.16)                       # where it has settled: drifts, thinning to a dusting
    # blades and stones that stand up through it: short upright dark gaps, most where the snow is thin
    bl=np.zeros((H,W),np.float32)
    for _ in range(1500):
        x,y=q.randint(2,W-3),q.randint(8,H-2); n=q.randint(3,8); l=q.uniform(-.35,.35)
        for j in range(n):
            xi=int(x+l*j); 
            if 0<=xi<W and y-j>=0: bl[y-j,xi]=max(bl[y-j,xi],1-j/n*.5)
    bl=np.clip(gf(bl,.55,.55)*1.9,0,1); al=cov*(1-bl*(.85-.45*sm(.55,1,cov))); al*=np.clip(.86+gr*.12,0,1); al*=sm(1.0,.74,r)
    gy,gx=np.gradient(hgt); sh=np.clip(.60-(gx*1.0+gy*1.7)*.55,0,1); sh=sh*.75+.25*np.clip(.5+gr*.12,0,1)
    dark=np.array([.42,.48,.57],np.float32); lite=np.array([.90,.93,.96],np.float32); col=dark+(lite-dark)*sh[...,None]; col=col*(.92+.08*sm(.3,1,cov))[...,None]
    a[424:600,i*336:i*336+W,:3]=col; a[424:600,i*336:i*336+W,3]=np.clip(al*.9,0,1)
Image.fromarray((np.clip(a,0,1)*255+.5).astype(np.uint8),'RGBA').save(sys.argv[2],quality=88,alpha_quality=92,method=5)
b=Image.open(sys.argv[2]).convert('RGBA'); o=Image.new('RGB',b.size,(60,72,40)); o.paste(b,(0,0),b); o.save('../sel/blz.jpg',quality=90)
