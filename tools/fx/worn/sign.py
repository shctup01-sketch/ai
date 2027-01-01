# 그린 마법진 두 장을 땅에서 나온 빛으로 바꾼다: circle = 갈라진 땅 틈으로 새는 빛, holy = 풀과 먼지 사이로 스미는 빛
# python sign.py in/fx.webp in/fx.json
import sys,json,numpy as np
from PIL import Image
P,Jn=sys.argv[1:3]; J=json.load(open(Jn)); A=Image.open(P).convert('RGBA'); a=np.asarray(A).astype(np.float32)/255
def gf(x,s):
    r=int(3*s+.5); k=np.exp(-.5*(np.arange(-r,r+1)/s)**2); k/=k.sum()
    for ax in (0,1): x=np.apply_along_axis(lambda v:np.convolve(np.pad(v,r,'wrap'),k,'valid'),ax,x)
    return x
def nz(q,h,w,*L): o=sum((lambda b:b/b.std()*k)(gf(q.normal(size=(h,w)),s)) for s,k in L); return o/o.std()
sm=lambda p,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-p)/(b-p),0,1))
def put(n,v): x,y,w,h=J[n][:4]; a[y:y+h,x:x+w,:3]=1; a[y:y+h,x:x+w,3]=np.clip(v,0,1)
def polar(h,w): yy,xx=np.mgrid[0:h,0:w].astype(np.float32); X=(xx-w/2+.5)/(w/2); Y=(yy-h/2+.5)/(h/2); return xx,yy,np.hypot(X,Y),np.arctan2(Y,X)
def rim(q,t,amp): return 1+amp*sum(np.sin(k*t+q.uniform(0,6.28))*q.uniform(.5,1)/k**.6 for k in (2,3,5,7,11,17))/2.2   # 둘레가 둥글지 않게
# circle: 땅이 갈라지고 틈 깊은 곳이 빛난다
_,_,w,h=J['circle'][:4]; q=np.random.RandomState(21); xx,yy,R,T=polar(h,w); s=w/320
wx,wy=nz(q,h,w,(13*s,1),(5*s,.5),(2*s,.22))*5.5*s,nz(q,h,w,(13*s,1),(5*s,.5),(2*s,.22))*5.5*s
def cracks(n,jit=1):   # 조각난 땅: 가장 가까운 두 점까지의 차
    p=q.uniform(-.1,1.1,(n,2))*[w,h]; r0=np.hypot((p[:,0]-w/2)/(w/2),(p[:,1]-h/2)/(h/2)); D=np.sort(np.stack([np.hypot(xx+wx-px,yy+wy-py) for px,py in p]),0); return D[1]-D[0]
big,small=cracks(46),cracks(190); wid=(1.15+.75*nz(q,h,w,(14*s,1)))*s; rr=R/rim(q,T,.16); body=sm(1.0,.62,rr)*(.35+.65*sm(.06,.42,rr)); live=sm(-.75,.55,nz(q,h,w,(22*s,1),(8*s,.5)))
L=np.exp(-(big/np.maximum(.5*s,wid*1.25))**1.3)*live; l=np.exp(-(small/(.75*s))**1.4)*sm(-.1,1.1,nz(q,h,w,(16*s,1),(6*s,.6)))*.5; v=np.maximum(L,l)*body; heat=gf(v,3.2*s)*.95+gf(v,9*s)*.8; gr=nz(q,h,w,(1.1*s,1),(.6*s,.5)); v=np.clip(v*.95+heat*(.72+.2*gr),0,1)*body**.35; put('circle',v)
# holy: 낮은 빛이 풀잎과 먼지에 걸린다
_,_,w,h=J['holy'][:4]; q=np.random.RandomState(34); xx,yy,R,T=polar(h,w); s=w/288; rr=R/rim(q,T,.2); pool=sm(1.0,.2,rr)**1.25; dap=sm(-.9,1.5,nz(q,h,w,(8*s,1),(3.5*s,.8)))
bl=np.zeros((h,w),np.float32)   # 짧은 풀잎: 바깥으로 눕는다
for _ in range(3000):
    r=np.sqrt(q.uniform())*.93; t=q.uniform(0,6.28); x=w/2+np.cos(t)*r*w/2; y=h/2+np.sin(t)*r*h/2; d=t+q.normal()*.75; n=int(q.uniform(3,10)*s); k=q.uniform(.2,.9)**1.4
    for i in range(n):
        X,Y=int(x+np.cos(d)*i),int(y+np.sin(d)*i)
        if 0<=X<w and 0<=Y<h: bl[Y,X]=max(bl[Y,X],k*(1-i/n*.6))
bl=gf(bl,.55*s)*1.5; v=pool*(.12+.36*dap)*(.72+.28*np.clip(nz(q,h,w,(.9*s,1)),-1,1.6))+np.clip(bl,0,1)*pool**.7*(.1+.9*dap)*.62; put('holy',v)
Image.fromarray((a*255+.5).astype(np.uint8),'RGBA').save(P,quality=90,alpha_quality=94,method=4); B=Image.open(P)
o=Image.new('RGB',(1040,520),(46,56,34)); [o.paste(c,(i*520+4,4),c) for i,n in enumerate(('circle','holy')) for c in [B.crop((J[n][0],J[n][1],J[n][0]+J[n][2],J[n][1]+J[n][3])).resize((512,512))]]; o.save('../sel/cir.jpg',quality=88)
