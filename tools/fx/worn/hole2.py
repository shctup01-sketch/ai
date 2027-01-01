# 블랙홀: 매끈한 공과 빛나는 고리를 찢긴 검은 연기와 어두운 소용돌이로
import numpy as np
from PIL import Image,ImageFilter
rng=np.random.default_rng(11); A=np.asarray(Image.open('in_hole0.webp').convert('RGBA')).astype(np.float32)/255; out=A.copy(); H,W=176,400
def nz(h,w,a,b): return np.asarray(Image.fromarray((rng.random((a,b))*255).astype('uint8')).resize((w,h),3)).astype(np.float32)/127.5-1
def samp(c,x,y):
    x=np.clip(x,0,c.shape[1]-1.01); y=np.clip(y,0,c.shape[0]-1.01); i,j=x.astype(int),y.astype(int); u,v=(x-i)[...,None],(y-j)[...,None]
    return c[j,i]*(1-u)*(1-v)+c[j,i+1]*u*(1-v)+c[j+1,i]*(1-u)*v+c[j+1,i+1]*u*v
gy,gx=np.mgrid[0:H,0:W].astype(np.float32); B1,B2=nz(H*2,W*2,26,58),nz(H*2,W*2,26,58); C1,C2=nz(H*2,W*2,70,160),nz(H*2,W*2,70,160)
pm=A.copy(); pm[...,:3]*=A[...,3:]
for n in range(16):
    j,i=divmod(n,4); c=pm[j*H:j*H+H,i*W:i*W+W]; a=n/16*6.283; sx,sy=int(40+26*np.cos(a)),int(40+22*np.sin(a))
    r0=np.hypot(gx-200,gy-88); wr=.28+.72*np.exp(-((r0-46)/13)**2); d1,d2=(B1[sy:sy+H,sx:sx+W]*8+C1[sy:sy+H,sx:sx+W]*1.6)*wr,(B2[sy:sy+H,sx:sx+W]*7+C2[sy:sy+H,sx:sx+W]*1.6)*wr
    q=samp(c,gx+d1,gy+d2); q0=np.dstack([np.asarray(Image.fromarray((np.clip(q[...,t],0,1)*255).astype('uint8')).filter(ImageFilter.GaussianBlur(3.2))).astype(np.float32)/255 for t in range(4)]); mk=np.exp(-((r0-46)/9)**2)[...,None]; q=q*(1-mk)+q0*mk; al=np.clip(q[...,3],0,1); rgb=q[...,:3]/np.maximum(al,1e-3)[...,None]; L=rgb@np.array([.3,.59,.11],np.float32)
    g=L[...,None]*np.array([.92,.86,1.06]); rgb=(g*.5+rgb*.5); rgb=rgb/(1+.8*rgb)*.85
    # 검은 덩이 둘레에 연기
    r=np.hypot((gx+d1*1.5-200),(gy+d2*1.5-88)); sm=np.clip((64-r)/24,0,1)**1.3*(.75+.25*C1[sy:sy+H,sx:sx+W]); na=al+(1-al)*sm*.85; dark=np.array([.035,.03,.045])
    rgb=(rgb*al[...,None]*(1-.55*sm[...,None])+dark*((1-al)*sm*.85+al*.55*sm)[...,None])/np.maximum(na,1e-3)[...,None]
    e=np.clip(np.minimum.reduce([gx,W-1-gx,gy,H-1-gy])/10,0,1); out[j*H:j*H+H,i*W:i*W+W]=np.dstack([rgb,na*e])
im=Image.fromarray((np.clip(out,0,1)*255).round().astype('uint8')); im.save('in/hole.webp',quality=88,alpha_quality=92,method=6)
V=Image.new('RGBA',(1600,704),(62,66,48,255)); V.alpha_composite(im.crop((0,0,1600,704))); V.convert('RGB').resize((1200,528)).save('../sel/look1.jpg',quality=88)
