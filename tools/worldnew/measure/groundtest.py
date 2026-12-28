# 바닥 방식 세 가지의 용량과 모습 견주기. 새 시장에서 이미 찍어 둔 바닥(k_*.webp)을 정답으로 쓴다.  python groundtest.py <저장소> 나갈.jpg
import sys,io,os,json,numpy as np
from PIL import Image,ImageDraw,ImageFont
from scipy import ndimage as ndi
R=sys.argv[1]+'/rpg/world/'; I0,J0,N=5,6,3
T={(i,j):Image.open(f'{R}k_{i}_{j}.webp').convert('RGB') for i in range(16) for j in range(16)}; tw,th=T[0,0].size
def area(i0,j0,n): o=Image.new('RGB',(tw*n,th*n)); [o.paste(T[i0+i,j0+j],(i*tw,j*th)) for i in range(n) for j in range(n)]; return np.asarray(o,np.float32)
def size(a,q): b=io.BytesIO(); Image.fromarray(np.clip(a,0,255).astype(np.uint8)).save(b,'WEBP',quality=q,method=6); return b.tell()
full=area(I0,J0,N); ha=(25*N)**2/1e4; allk=sum(os.path.getsize(f'{R}k_{i}_{j}.webp') for i in range(16) for j in range(16)); mb_full=allk/1e6/((400*400)/1e4)
# 섞기: 색과 빛은 1 m에 10점으로 통째로, 가까운 결은 두 가지 무늬를 자리마다 돌려 가며 겹친다
S=4; h,w=full.shape[:2]; low=np.asarray(Image.fromarray(full.astype(np.uint8)).resize((w//S,h//S),Image.LANCZOS),np.float32); lowq=np.asarray(Image.open(io.BytesIO((lambda b:(Image.fromarray(low.astype(np.uint8)).save(b,'WEBP',quality=80,method=6),b.getvalue())[1])(io.BytesIO()))).convert('RGB'),np.float32); mb_low=size(low,80)/1e6/ha
up=np.asarray(Image.fromarray(lowq.astype(np.uint8)).resize((w,h),Image.BICUBIC),np.float32)
def rough(a): g=a.mean(2); return ndi.gaussian_filter(np.abs(g-ndi.gaussian_filter(g,3)),14)
src=area(I0+N+1,J0-2,2); sg=src/np.maximum(8,np.stack([ndi.gaussian_filter(src[...,c],(3,6)) for c in range(3)],-1)); rs=rough(src); hi,lo=np.percentile(rs,82),np.percentile(rs,12)
def patch(t):
    best=None; P=300
    for y in range(0,src.shape[0]-P,60):
        for x in range(0,src.shape[1]-2*P,80):
            v=abs(rs[y:y+P,x:x+2*P].mean()-t)+rs[y:y+P,x:x+2*P].std()
            if best is None or v<best[0]: best=(v,y,x)
    _,y,x=best; return sg[y:y+P,x:x+2*P]
D=[patch(lo),patch(hi)]
def hexmix(d,seed):
    """each point blends three copies of the pattern, taken from random places, on a skewed lattice: no repeat, no seam"""
    H,W=d.shape[:2]; yy,xx=np.mgrid[0:h,0:w].astype(np.float32); u=xx/170; v=yy/82; sk=u-v*.57735; tr=v*1.1547; a,b=np.floor(sk),np.floor(tr); f,g=sk-a,tr-b; up_=(f+g)<1
    P=[(a+(~up_),b+(~up_),np.where(up_,1-f-g,f+g-1)),(a+1,b,np.where(up_,f,1-g)),(a,b+1,np.where(up_,g,1-f))]; num=0; den=0
    for A,B,wg in P:
        q=(A.astype(np.int64)*7349+B.astype(np.int64)*9151+seed*331)&0xffffffff; q=((q^(q>>13))*1274126177)&0xffffffff; ox=(q%W); oy=((q>>11)%H); s=d[(yy.astype(int)+oy)%H,(xx.astype(int)+ox)%W]; k=(wg**5)[...,None]; num=num+(s-1)*k; den=den+k*k
    return 1+num/np.sqrt(den)
m=np.clip((rough(full)-lo)/(hi-lo),0,1)[...,None]; mix=up*(hexmix(D[0],1)*(1-m)+hexmix(D[1],2)*m)
det=sum(size(np.clip(d*128,0,255),80) for d in D)/1e6
rep=np.tile(T[I0,J0],(N,N,1)).astype(np.float32); F=lambda q,s:ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-%s.ttc'%q,s,index=1)
Lm=lambda km2,mb:'%d MB'%round(km2*100*mb)
rows=[(full,'1. 통째로 찍기','땅 전체를 그림으로. 가장 곱지만 새 월드면 약 %s, 너무 커요'%Lm(2.9,mb_full)),(mix,'2. 섞기 (추천)','색과 빛만 통째로, 가까운 결은 겹쳐서. 약 %s. 돌바닥은 조금 흐려요'%Lm(2.9,mb_low)),(rep,'3. 되풀이 무늬','같은 네모를 이어 붙이기. 용량은 거의 없지만 네모가 보여요')]
W=1280; ph=430; b=74; o=Image.new('RGB',(W,(ph+b)*3),(24,24,30)); g=ImageDraw.Draw(o)
for n,(a,t,s) in enumerate(rows): c=Image.fromarray(np.clip(a,0,255).astype(np.uint8)).resize((int(w*.67),int(h*.67)),Image.LANCZOS).crop((560,60,560+W,60+ph)); o.paste(c,(0,n*(ph+b)+b)); f=F('Bold',34); y=n*(ph+b)+b/2; g.text((24,y),t,font=f,fill=(255,255,255),anchor='lm'); g.text((46+g.textlength(t,font=f),y+1),s,font=F('Regular',26),fill=(206,206,216),anchor='lm')
o.save(sys.argv[2],quality=90); e=lambda a:float(np.sqrt(((a-full)**2).mean())); print(json.dumps(dict(full_mb_ha=round(mb_full,3),mix_mb_ha=round(mb_low,3),detail_mb=round(det,3),err_mix=round(e(mix),1),err_blur=round(e(up),1))))
