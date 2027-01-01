# 궁수: 핏줄을 진짜 피처럼, 바람의 그물무늬를 결로, 깃을 어둡게 / 마법사 보호막: 그은 테두리를 찢긴 서리 막으로
import numpy as np
from PIL import Image,ImageFilter
rng=np.random.default_rng(9)
def nz(h,w,a,b): return np.asarray(Image.fromarray((rng.random((max(2,a),max(2,b)))*255).astype('uint8')).resize((w,h),3)).astype(np.float32)/127.5-1
def bl(x,r): return np.asarray(Image.fromarray(np.clip(x,0,255).astype('uint8')).filter(ImageFilter.GaussianBlur(r))).astype(np.float32)
W=np.array([.3,.59,.11],np.float32)
def save(A,p): Image.fromarray(np.clip(A,0,255).round().astype('uint8')).save(p,quality=90,alpha_quality=95,method=6)
A=np.asarray(Image.open('in_ranger1.webp').convert('RGBA')).astype(np.float32).copy()
c=A[1552:1832]; a=c[...,3:]; p=bl(c[...,:3]*a/255,2); al=bl(np.repeat(a,3,2),1.7)[...,:1]; q=p/np.maximum(al/255,1e-2); L=(q@W)[...,None]; A[1552:1832,:,:3]=np.minimum(L*np.array([1.35,.42,.34])+np.array([26,6,4]),[118,34,26]); A[1552:1832,:,3:]=al*.82
# 바람 줄기: 가로로만 뭉개 결을 살림
g=A[912:1136]; a=g[...,3]; k=np.zeros_like(a); n=0
for d in range(-26,27,2):
    w=1-abs(d)/30; k+=w*np.roll(a,d,1); n+=w
a2=k/n; cell=np.zeros_like(a2)
for cy in range(2):
    for cx in range(5):
        s=(slice(cy*112,cy*112+112),slice(cx*352,cx*352+352)); x=np.linspace(0,1,352)[None]; f=np.clip(x/.25,0,1)*np.clip((1-x)/.05,0,1); m=.55+.45*nz(112,352,14,3); cell[s]=a2[s]*f*np.clip(m,.1,1)
g[...,3]=cell*1.05; g[...,:3]=np.minimum(g[...,:3],200)
# 깃
f=A[264:368,:832]; L=(f[...,:3]@W)[...,None]; f[...,:3]=L*np.array([.60,.56,.49])
save(A,'in/ranger.webp')
B=np.asarray(Image.open('in_grace1.webp').convert('RGBA')).astype(np.float32).copy(); y,x=np.mgrid[0:224,0:192].astype(np.float32)
for i in range(10):
    s=(slice(608,832),slice(i*192,i*192+192)); c=B[s]; a=bl(np.repeat(c[...,3:],3,2),1.6)[...,0]; r=np.hypot((x-96)/84,(y-112)/100); th=np.arctan2(y-112,x-96)
    m=np.clip(.38+.95*nz(224,192,7,6)+.35*nz(224,192,26,22),0,1); rim=np.clip(1-np.clip((r-.80)/.2,0,1)*.55,0,1); L=(c[...,:3]@W)[...,None]
    B[s][...,3]=np.clip(a*m*rim*1.15,0,255); B[s][...,:3]=np.minimum(L*np.array([.80,.95,1.12])+8,[170,190,210])
# 시계 원과 바늘: 풀에 그을린 자국
D=B[:352,:480]; yy,xx=np.mgrid[0:352,0:480]; wy=np.clip(yy+5*nz(352,480,26,70)+2.2*nz(352,480,9,71),0,351).astype(int); wx=np.clip(xx+5*nz(352,480,26,80)+2.2*nz(352,480,9,81),0,479).astype(int); S0=D[wy,wx].copy()
a=bl(np.repeat(S0[...,3:],3,2),2.4)[...,0]; m=np.clip(.72+.75*nz(352,480,44,60)+.45*nz(352,480,150,205),.12,1.1); edge=np.clip(a*2.3*m,0,230); g=np.clip(nz(352,480,12,14)*1.5+.05,0,1)*S0[...,3]/255
D[...,:3]=np.dstack([22+150*g,19+138*g,17+112*g]); D[...,3]=edge
save(B,'in/grace.webp')
def view(im,box,n):
    V=Image.new('RGBA',im.size,(62,66,48,255)); V.alpha_composite(im); return V.crop(box).convert('RGB')
R=Image.new('RGB',(1792,820)); R.paste(view(Image.open('in/grace.webp').convert('RGBA'),(0,608,1792,832),0),(0,0)); q=Image.open('in/ranger.webp').convert('RGBA'); R.paste(view(q,(0,264,1792,368),0),(0,226)); R.paste(view(q,(0,912,1792,1136),0),(0,332)); R.paste(view(q,(0,1552,1792,1832),0),(0,558)); R.resize((1400,640),1).save('../sel/so2.jpg',quality=88)
# 짐승 발자국: 빛나는 테두리를 흙에 눌린 자국으로 (원본은 in_nature0.webp의 칸)
N=np.asarray(Image.open('in/nature.webp').convert('RGBA')).astype(np.float32).copy(); c=np.asarray(Image.open('in_nature0.webp').convert('RGBA')).astype(np.float32)[80:304,560:784]
v=(c[...,:3]@W)*c[...,3]/255; f=bl(np.repeat(np.clip((v-70)/70,0,1)[...,None]*255,3,2),4)[...,0]/255; m=np.clip((f-.28)/.22,0,1); m=bl(np.repeat(m[...,None]*255,3,2),1.4)[...,0]/255*np.clip(.82+.35*nz(224,224,40,40),.3,1)
rim=np.clip(np.roll(np.roll(m,4,0),3,1)-m,0,1)*.55; t=np.clip(m+rim,1e-3,1); dk=np.array([30,23,14]); lt=np.array([122,104,74]); q=(m[...,None]*dk+rim[...,None]*lt)/np.maximum(m+rim,1e-3)[...,None]
N[80:304,560:784,:3]=q; N[80:304,560:784,3]=np.clip(m*.86+rim,0,1)*235
save(N,'in/nature.webp'); V=Image.new('RGBA',(224,224),(72,84,40,255)); V.alpha_composite(Image.open('in/nature.webp').convert('RGBA').crop((560,80,784,304))); V.convert('RGB').resize((448,448),3).save('../sel/paw2.jpg',quality=90)
