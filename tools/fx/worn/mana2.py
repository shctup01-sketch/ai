# 마나 샤워와 서리 덫, 잎 고리 다시 칠하기. mana.webp의 구름은 검푸른 비구름으로, 빗줄기는 가늘게. 덫의 원판은 낮은 얼음 조각으로, 잎 고리는 흩어진 잎으로
import numpy as np
from PIL import Image,ImageFilter
rng=np.random.default_rng(7)
A=np.asarray(Image.open('in_mana0.webp').convert('RGBA')).astype(np.float32)/255
out=A.copy()
def blur(a,r): return np.asarray(Image.fromarray((np.clip(a,0,1)*255).astype('uint8')).filter(ImageFilter.GaussianBlur(r))).astype(np.float32)/255
# 구름: 밝기만 남겨 어두운 회청색으로, 안쪽 푸른 빛은 번개처럼 옅게. 가장자리는 찢긴 안개
noise=np.asarray(Image.fromarray((rng.random((18,32))*255).astype('uint8')).resize((256,144),3)).astype(np.float32)/255
n2=np.asarray(Image.fromarray((rng.random((48,86))*255).astype('uint8')).resize((256,144),3)).astype(np.float32)/255
nz=0.6*noise+0.4*n2; yy=np.linspace(0,1,144)[:,None]
for j in range(4):
  for i in range(4):
    c=A[j*144:j*144+144,i*256:i*256+256]; rgb,a=c[...,:3],c[...,3]
    L=rgb@np.array([.3,.59,.11],np.float32); sat=rgb[...,2]-rgb[...,0]
    lo=np.percentile(L[a>.5],4); hi=np.percentile(L[a>.5],97); t=np.clip((L-lo)/(hi-lo),0,1)**1.25
    d=np.array([.085,.095,.12]); m=np.array([.43,.46,.52]); col=d+(m-d)*t[...,None]
    gl=np.clip((sat-.42)/.3,0,1)*a; gl=blur(gl,5); col=col+gl[...,None]*np.array([.16,.27,.42])
    sh=np.roll(nz,(i*23+j*7,i*41+j*13),(0,1))
    ab=blur(a,7); e=np.clip((ab-.18-.55*sh*(1-.25*ab))/.42,0,1); al=np.minimum(a,1)*e*(1-.35*np.clip((yy-.62)/.3,0,1))*.9
    out[j*144:j*144+144,i*256:i*256+256]=np.dstack([np.clip(col,0,1),al])
# 비: 흰 머리를 지우고 가는 물줄기로, 바닥의 푸른 소용돌이는 젖은 빛만 남긴다
Rn=A[576:]; rgb,a=Rn[...,:3],Rn[...,3]; L=rgb@np.array([.3,.59,.11],np.float32)
st=blur(a,0.6); v=Image.fromarray((np.clip(a*np.clip(L*1.3,0,1),0,1)*255).astype('uint8'))
va=np.asarray(v).astype(np.float32)/255; s=np.zeros_like(va)
for k in range(0,14): s=np.maximum(s,np.roll(va,-k,0)*(1-k/16))
for q in range(3): s[q*288:q*288+14]*=np.linspace(0,1,14)[:,None]
h=np.tile(np.concatenate([np.ones(176),np.linspace(1,0,20),np.zeros(92)]),3)[:,None]   # 위: 빗줄기, 아래: 바닥
rain=np.clip(s*.62,0,.62)*h; floor=np.clip(a*(.25+.5*L),0,1)*.62*(1-h); al=np.maximum(rain,floor)
t=np.clip(L*1.1,0,1)[...,None]; cr=np.array([.40,.53,.66])+(np.array([.72,.82,.90])-np.array([.40,.53,.66]))*t
out[576:]=np.dstack([np.broadcast_to(cr,rgb.shape),al])
Image.fromarray((np.clip(out,0,1)*255).round().astype('uint8')).save('in/mana.webp',quality=88,alpha_quality=92,method=6)
# 서리 덫: 얼음 조각 몇이 낮게 솟고 둘레에 서리
B=Image.open('in/bliz.webp').convert('RGBA'); R=Image.open('in_ranger0.webp').convert('RGBA'); W=Image.new('RGBA',(896,544))
def put(cell,x,y,h,f=0,al=1.0):
    q=B.crop((cell*200,0,cell*200+200,232)); w=int(200*h/232); q=q.resize((w,int(h)),3)
    if f: q=q.transpose(0)
    p=np.asarray(q).astype(np.float32); g=p[...,:3].mean(2,keepdims=True); p[...,:3]=np.clip((p[...,:3]*.8+g*.2)*.82,0,255); p[...,3]*=al; q=Image.fromarray(p.astype('uint8')); W.alpha_composite(q,(int(x-w/2),int(y-h*.79)))
for i,(x,y,w) in enumerate([(448,330,620),(330,350,360),(590,300,380)]):
    q=B.crop((i*336,424,i*336+336,600)).resize((w,int(w*.524)),3); p=np.asarray(q).astype(np.float32); p[...,3]*=.62; p[...,:3]*=.86; W.alpha_composite(Image.fromarray(p.astype('uint8')),(int(x-w/2),int(y-w*.262)))
for c,x,y,h,f in [(2,300,300,270,0),(0,610,290,250,1),(4,455,380,380,0),(3,640,420,190,1)]: put(c,x,y,h,f)
w=W.resize((224,136),1); R.paste(Image.new('RGBA',(224,136)),(1344,128)); R.paste(w,(1344,128)); Q=np.asarray(R.crop((0,0,960,56))).astype(np.float32); l=Q[...,:3].max(2,keepdims=True)/255; Q[...,:3]=Q[...,:3]*(1-.52*np.clip((l-.35)/.45,0,1)); R.paste(Image.fromarray(Q.astype('uint8')),(0,0))   # 화살의 흰 깃과 촉을 바랜 깃과 쇠로
R.save('in/ranger.webp',quality=90,alpha_quality=95,method=6)
# 잎 고리: 둥근 띠를 풀어 바람에 몰린 잎 무더기로
N=Image.open('in_nature20.webp').convert('RGBA'); w=np.asarray(N.crop((0,0,512,512))).astype(np.float32)/255
gy,gx=np.mgrid[0:512,0:512].astype(np.float32); dx,dy=gx-256,gy-256; r=np.hypot(dx,dy)/256; an=np.arctan2(dy,dx)
band=.5+.5*np.sin(an*2+r*5.2+.7)+.35*np.sin(an*5-r*3+1.9); k=np.clip((band-.35)/.5,0,1)
# 같은 잎을 반지름을 달리해 세 번 얹어 고리 모양을 흩는다
acc=Image.new('RGBA',(512,512))
for s,rot,off in ((1.0,0,0),(.72,130,1.4),(.45,250,2.6)):
    q=Image.fromarray((w*255).astype('uint8')).rotate(rot,3).resize((int(512*s),)*2,1); z=Image.new('RGBA',(512,512)); z.paste(q,(int(256-256*s),)*2); p=np.asarray(z).astype(np.float32)
    b=.5+.5*np.sin(an*2+r*6+off*2.1)+.4*np.sin(an*3-r*7+off); m=np.clip((b-.5)/.35,0,1); p[...,3]*=m*(1 if s==1 else .9); g=p[...,:3]@np.array([.3,.59,.11]); p[...,:3]=np.clip((g[...,None]*np.array([.92,.96,.62])*.55+p[...,:3]*.45)*.8,0,255); acc.alpha_composite(Image.fromarray(p.astype('uint8')))
N.paste(acc,(0,0)); N.save('in/nature2.webp',quality=90,alpha_quality=95,method=6)
# 보기
V=Image.new('RGBA',(1560,900),(62,66,48,255)); M=Image.open('in/mana.webp').convert('RGBA')
for i in range(3): V.alpha_composite(M.crop((i*256,i*144,i*256+256,i*144+144)),(i*260,0))
for i in range(4): V.alpha_composite(M.crop((i*168,576,i*168+168,864)),(i*175,160))
V.alpha_composite(w_:=Image.open('in/ranger.webp').convert('RGBA').crop((1344,128,1568,264)).resize((672,408),1),(0,470)); V.alpha_composite(acc,(1040,0)); V.alpha_composite(Image.open('in_nature20.webp').convert('RGBA').crop((0,0,512,512)).resize((350,350)),(1100,530)); V.alpha_composite(Image.open('in_ranger0.webp').convert('RGBA').crop((1344,128,1568,264)),(760,500))
V.convert('RGB').save('../sel/look1.jpg',quality=88)
# 잎 고리 대신 바람에 몰린 낱낱의 잎 (위의 고리 조각은 쓰지 않는다)
T=Image.open('in/nature.webp').convert('RGBA'); acc=Image.new('RGBA',(512,512)); L=[]
for i in range(210):
    a=rng.random()*6.283; r=(rng.random()**.62)*246; dens=.5+.5*np.sin(a*2+r/256*5.5); 
    if rng.random()>.18+.82*dens: continue
    L.append((r,a,rng.integers(0,16),rng.uniform(15,30),rng.random()*360,rng.uniform(.5,.95)))
for r,a,c,s,rot,al in L:
    q=T.crop((int(c)*80,0,int(c)*80+80,80)).rotate(rot,3,expand=True); k=s/80; q=q.resize((max(4,int(q.width*k)),max(4,int(q.height*k))),1); p=np.asarray(q).astype(np.float32)
    g=p[...,:3]@np.array([.3,.59,.11]); tint=np.array([[.86,.98,.50],[1.05,.92,.50],[.95,.74,.42]])[int(c)%3]; p[...,:3]=np.clip((g[...,None]*tint*.7+p[...,:3]*.3)*.78,0,255); p[...,3]*=al*min(1,(252-r)/40+.15)
    q=Image.fromarray(np.clip(p,0,255).astype('uint8')); acc.alpha_composite(q,(int(np.clip(256+r*np.cos(a)-q.width/2,0,511-q.width)),int(np.clip(256+r*np.sin(a)-q.height/2,0,511-q.height))))
N=Image.open('in_nature20.webp').convert('RGBA'); N.paste(acc,(0,0)); N.save('in/nature2.webp',quality=90,alpha_quality=95,method=6)
V=Image.new('RGBA',(1040,520),(62,66,48,255)); V.alpha_composite(acc); V.alpha_composite(acc.resize((512,246),1),(520,100)); V.convert('RGB').save('../sel/look1.jpg',quality=88)
