# 보조 마법 그림: 벌집 막 → 흐르는 힘의 막, 시계 → 땅에 탄 해시계 자국(톱니 뺌), 연꽃 → 땅에서 피어오르는 빛줄기, 빛기둥은 먼지 낀 햇살로. python grace2.py <옛 grace.webp> <나올 것>
import sys,numpy as np
from PIL import Image
a=np.asarray(Image.open(sys.argv[1]).convert('RGBA')).astype(np.float32)/255; a=a.copy(); N0=a.copy()
def gf(x,sx,sy=None,m='wrap'):
    for ax,s in ((1,sx),(0,sy or sx)):
        if s<=0: continue
        r=max(1,int(3*s+.5)); k=np.exp(-.5*(np.arange(-r,r+1)/s)**2); k/=k.sum(); x=np.apply_along_axis(lambda v:np.convolve(np.pad(v,r,m),k,'valid'),ax,x)
    return x
def nz(q,h,w,*L): o=sum((lambda b:b/b.std()*k)(gf(q.normal(size=(h,w)),s)) for s,k in L); return o/o.std()
sm=lambda p,q,x:(lambda t:t*t*(3-2*t))(np.clip((x-p)/(q-p),0,1))
q=np.random.RandomState(7)
def burn(m,wear,gr,hot,cold):   # a line burnt in: a dark char about it, ember-gold where it is still whole
    core=np.clip(gf(m,.7,m='edge')*1.1,0,1)*(.12+.88*sm(-.8,.55,wear))*(.75+.25*np.clip(.5+gr*.4,0,1)); ch=np.clip(gf(m,2.6,m='edge')*1.5,0,1)*(.45+.55*sm(-1,.6,wear)); al=np.clip(ch*.62+core*.75,0,1); t=(core/(core+ch*.45+1e-4))[...,None]; return np.dstack([np.array(cold)*(1-t)+np.array(hot)*t,al])
# 시계판
d=N0[:352,:352]; yy,xx=np.mgrid[0:352,0:352].astype(np.float32); R=np.hypot(xx-160*1.1+.0,yy-176); cx=cy=None
m=d[...,3]; ys,xs=np.nonzero(m>.5); cx,cy=(xs.min()+xs.max())/2,(ys.min()+ys.max())/2; rr=(xs.max()-xs.min())/2; R=np.hypot(xx-cx,yy-cy)/rr; L=d[...,:3].max(-1)*m
keep=((R>.64)|((R>.285)&(R<.345))).astype(np.float32); m2=m*keep; rim=sm(.90,.93,R); m2=m2*(1-rim)+rim*(np.exp(-((R-.965)/.011)**2)+.8*np.exp(-((R-.915)/.007)**2))   # the solid brass rim becomes two scored lines
th=np.arctan2(yy-cy,xx-cx); ray=sum(np.exp(-((((th-k*np.pi/6+np.pi)%(2*np.pi)-np.pi)*R*rr)/1.1)**2) for k in range(12))*sm(.35,.37,R)*sm(.62,.56,R)*.75; m2=np.clip(m2+ray,0,1)
b=burn(m2,nz(q,352,352,(20,1),(6,.8),(2,.6)),nz(q,352,352,(1,1)),(.80,.60,.30),(.07,.05,.035)); a[:352,:352]=b
for i in (0,1):
    h=N0[:352,352+i*64:416+i*64]; b=burn(h[...,3],nz(q,352,64,(9,1),(3,.7)),nz(q,352,64,(1,1)),(.86,.68,.38),(.07,.05,.035)); a[:352,352+i*64:416+i*64]=b
# 막: 공 위를 흐르는 실핏줄 같은 힘. 가장자리에서 진하고 가운데는 비어 몸이 보인다
W,H=192,224; yy,xx=np.mgrid[0:H,0:W].astype(np.float32); s0=N0[608:832,0:192,3]; ys,xs=np.nonzero(s0>.3); cx,cy=(xs.min()+xs.max())/2,(ys.min()+ys.max())/2; rx,ry=(xs.max()-xs.min())/2,(ys.max()-ys.min())/2; X,Y=(xx-cx)/rx,(yy-cy)/ry; r=np.hypot(X,Y); Z=np.sqrt(np.clip(1-r*r,0,1)); T=512
tex=nz(q,256,T,(20,1),(9,.7),(4,.45)); tx2=nz(q,256,T,(26,1),(11,.7)); ridge=1-np.abs(tex)/1.1; ridge=np.clip(ridge,0,1)**5; veil=np.clip(tx2*.35+.45,0,1)
def smp(t,u,v): u=(u%1)*T; v=np.clip(v,0,1)*254; i,j=u.astype(int)%T,v.astype(int); fu,fv=u-np.floor(u),v-j; i2=(i+1)%T; return (t[j,i]*(1-fu)+t[j,i2]*fu)*(1-fv)+(t[j+1,i]*(1-fu)+t[j+1,i2]*fu)*fv
lon,lat=np.arctan2(X,Z+1e-3)/(2*np.pi),np.arcsin(np.clip(Y,-1,1))/np.pi+.5; inside=sm(1.0,.965,r)
for f in range(10):
    o=f/10; wob=.02*np.sin(6.28*(o+lat*2)); fr=smp(ridge,lon+o+wob,lat); bk=smp(ridge,-lon+.5+o+wob,lat); v=smp(veil,lon*1+o*1+.3,lat); limb=np.clip(r,0,1)**5
    k=(fr*.75*(.25+.75*limb)+bk*.22+limb*(.20+.55*v)+v*.05)*inside+np.exp(-((r-.985)/.018)**2)*.34*(.35+.9*v); k=np.clip(k,0,1); ho=np.clip(fr*limb*1.5+np.exp(-((r-.985)/.014)**2)*.4*v,0,1)[...,None]
    a[608:832,f*192:f*192+192]=np.dstack([np.array([.26,.42,.66])*(1-ho)+np.array([.74,.86,.97])*ho,k])
# 빛기둥: 먼지 결을 넣고 아래 둥근 빛을 흩는다
for f in range(8):
    c=a[832:1184,f*144:f*144+144]; n=nz(q,352,144,(10,1),(4,.6)); ve=gf(q.normal(size=(352,144)),2.2,40); ve/=ve.std(); yy=np.arange(352)[:,None]/352; c[...,3]*=np.clip(.70+.07*n+.20*ve,0.1,1.05)*(1-.45*sm(.86,.97,yy)); c[...,3]=np.clip(gf(c[...,3],1.1,0,m='edge'),0,1); c[...,:3]=c[...,:3]*.55+np.array([.93,.84,.62])*.45*c[...,:3].max(-1,keepdims=True)
# 연꽃 자리: 둥글게 피어오르는 빛줄기(8장: 자라남), 앞 반과 뒤 반
for row,front in ((1600,1),(1756,0)):
    src=N0[row:row+156]; base=0
    for f in range(8):
        W,H=216,156; yy,xx=np.mgrid[0:H,0:W].astype(np.float32); o=np.zeros((H,W),np.float32); g=(f+1)/8; qq=np.random.RandomState(90+front)
        for j in range(26):
            t=np.pi*(j+.5+qq.uniform(-.4,.4))/26; t=t if front else t+np.pi; rad=80*(.45+.55*g); x0=108+np.cos(t)*rad; y0=112+np.sin(t)*rad*.48; hh=(30+62*qq.rand())*(.25+.75*g)*(.75+.25*np.sin(f*1.1+j*2)); wd=3.4+4.6*qq.rand(); lean=qq.uniform(-.25,.25)+np.cos(t)*.25
            v=(y0-yy)/hh; xc=x0+(y0-yy)*lean+np.sin(v*5+j+f*.8)*2.2*np.clip(v,0,1); o+=np.exp(-((xx-xc)/(wd*(1-.65*np.clip(v,0,1))))**2)*sm(-.06,.05,v)*np.clip(1-v,0,1)**1.3*(.20+.34*qq.rand())
        o=np.clip(gf(o,1.2,m='edge'),0,1); ho=np.clip(o*1.3-.35,0,1)[...,None]; a[row:row+156,f*216:f*216+216]=np.dstack([np.array([.84,.70,.44])*(1-ho)+np.array([1,.95,.82])*ho,o*.9])
Image.fromarray((np.clip(a,0,1)*255+.5).astype(np.uint8),'RGBA').save(sys.argv[2],quality=88,alpha_quality=92,method=4)
b=Image.open(sys.argv[2]).convert('RGBA'); o=Image.new('RGB',b.size,(60,72,40)); o.paste(b,(0,0),b); o.thumbnail((1500,1500)); o.save('../sel/gra.jpg',quality=88)
