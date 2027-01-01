# 기사 그림: 금 문장 방패를 무늬 없는 낡은 쇠로, 벽돌의 흰 번쩍임과 구슬진 핏줄을 가라앉힘
import numpy as np
from PIL import Image,ImageFilter
rng=np.random.default_rng(5); im=Image.open('orig/knight.webp').convert('RGBA'); A=np.asarray(im).astype(np.float32)
def nz(h,w,a,b): return np.asarray(Image.fromarray((rng.random((a,b))*255).astype('uint8')).resize((w,h),3)).astype(np.float32)/127.5-1
def bl(x,r): return np.asarray(Image.fromarray(np.clip(x,0,255).astype('uint8')).filter(ImageFilter.GaussianBlur(r))).astype(np.float32)
lum=lambda c:c@np.array([.3,.59,.11],np.float32)
# 방패 288x416
c=A[:416,:288,:3].copy(); L=lum(c); sat=c.max(2)-c.min(2); gold=np.clip((c[...,0]-c[...,2]-22)/30,0,1); gold=bl(gold*255,1.5)/255
y,x=np.mgrid[0:416,0:288].astype(np.float32); inner=np.clip(1-np.maximum(np.abs(x-144)/92,0)**6,0,1)*np.clip((y-40)/14,0,1)*np.clip((330-y)/40,0,1); em=np.clip(np.exp(-((x-144)/70)**4-((y-185)/130)**4)*1.25,0,1)*inner
steel=72+20*np.clip(1-((x-112)/150)**2,-.4,1)+13*nz(416,288,26,18)+10*nz(416,288,104,72)+5*nz(416,288,208,144)
sc=np.abs(nz(416,288,9,150)); steel-=14*np.clip((sc-.72)/.2,0,1)
L2=L*(1-em)+steel*em; st=np.dstack([L2*.98,L2*.97,L2*.96]); rust=np.clip(nz(416,288,20,14)*1.3-.35,0,1)[...,None]; st=st*(1-.45*rust)+np.dstack([L2*.95,L2*.72,L2*.52])*.45*rust
ir=np.dstack([L*.60,L*.53,L*.45]); g=(gold*(1-em))[...,None]; out=st*(1-g)+ir*g; out=np.minimum(out,150+(out-150)*.25); A[:416,:288,:3]=out
# 벽돌 944.. 4칸
c=A[0:264,944:944+480,:3]; L=lum(c); k=np.clip((L-95)/70,0,1); b=bl(c,2.2); c=c*(1-k[...,None])+b*k[...,None]; c=np.minimum(c,105+(c-105)*.18); A[0:264,944:1424,:3]=c*np.array([1.0,.97,.92])
# 핏줄
c=A[1512:2073,:,:]; a=c[...,3:]; p=c[...,:3]*a/255; p=bl(p,2.4); al=bl(np.repeat(a,3,2),2.0)[...,:1]; q=p/np.maximum(al/255,1e-2); L=lum(q)[...,None]; q=np.minimum(L*np.array([1.35,.42,.34])+np.array([26,6,4]),[118,34,26]); A[1512:2073,:,:3]=q; A[1512:2073,:,3:]=al*.82
im=Image.fromarray(np.clip(A,0,255).round().astype('uint8')); im.save('in/knight.webp',quality=90,alpha_quality=95,method=6)
V=Image.new('RGBA',(1536,420),(62,66,48,255)); V.alpha_composite(im.crop((0,0,1536,420))); W=Image.new('RGBA',(1536,380),(62,66,48,255)); W.alpha_composite(im.crop((0,1512,1536,1892))); R=Image.new('RGB',(1536,800)); R.paste(V.convert('RGB'),(0,0)); R.paste(W.convert('RGB'),(0,420)); R.resize((1152,600),1).save('../sel/kn2.jpg',quality=88)
