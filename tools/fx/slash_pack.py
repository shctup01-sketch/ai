# 칼 자국 칸들을 한 장으로: rpg/fx/slash_m.webp, slash_f.webp, slash.json
import pickle,json,sys
import numpy as np
from PIL import Image
R='../../rpg/'; CH=json.load(open(R+'chars/chars.json',encoding='utf-8')); O={}
for ch,k in(('knight_m','m'),('knight_f','f')):
    C,a,b=pickle.load(open('cells_%s.pkl'%ch,'rb')); ms=CH[ch]['ka']['atk']['ms']; T=np.r_[0,np.cumsum(ms)]; L=(T[b]-(T[a-1]-5))
    it=sorted(C.items(),key=lambda q:-q[1][0].shape[0]); W=1024; x=y=h=0; pos={}
    for key,(im,ox,oy) in it:
        hh,ww=im.shape[:2]
        if x+ww>W: x=0; y+=h+2; h=0
        pos[key]=(x,y,ww,hh,round(ox,1),round(oy,1)); x+=ww+2; h=max(h,hh)
    S=np.zeros((y+h,W,4),np.uint8)
    for key,(im,ox,oy) in it: x,y0,ww,hh=pos[key][:4]; S[y0:y0+hh,x:x+ww]=im
    Image.fromarray(S,'RGBA').save(R+'fx/slash_%s.webp'%k,quality=86,alpha_quality=88,method=6,exact=False)
    q=[0]*(8*(b+5-a)*2*6); 
    for (d,n,l),v in pos.items():
        i=((d*(b+5-a)+(n-a))*2+l)*6; q[i:i+6]=[int(z) if float(z).is_integer() else float(z) for z in v]
    O[k]={'a':a,'b':b,'t':round(float(T[b]),1),'s':round(float(L*.2),1),'q':q}; print(ch,S.shape,round(S.size/1e6,1),'MB',a,b,T[b],L)
json.dump(O,open(R+'fx/slash.json','w'),separators=(',',':'))
