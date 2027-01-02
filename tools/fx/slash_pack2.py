# 칸들을 한 장씩으로: slash2.py → rpg/fx/slash_m|f.webp, slash_map_m|f.webp(미는 지도), slash.json · slash3.py → slash3_m|f.webp, slash3.json (게임에는 없음)
import pickle,json,sys,math,os
import numpy as np
from PIL import Image
from slash import BJ,CH
R=os.environ.get('RPG','../../rpg/')
def sheet(C,ch,first=(),bg=0,W=1024):
    it=[(('r',i),(im,0,0)) for i,im in enumerate(first)]+sorted(C.items(),key=lambda q:-q[1][0].shape[0]); x=y=h=0; pos={}
    for key,(im,ox,oy) in it:
        hh,ww=im.shape[:2]
        if x+ww>W or (first and key[0]!='r' and h and not any(k[0]!='r' for k in pos)): x=0; y+=h+2; h=0
        pos[key]=(x,y,ww,hh,round(float(ox),1),round(float(oy),1)); x+=ww+2; h=max(h,hh)
    S=np.zeros((y+h,W,ch),np.uint8)
    if bg: S[...,0]=S[...,1]=128
    for key,(im,ox,oy) in it: a,b,ww,hh=pos[key][:4]; S[b:b+hh,a:a+ww]=im
    return S,pos
nz=lambda v:[int(z) if float(z).is_integer() else float(z) for z in v]
def swing(ch,a,b):   # where the point of the sword is when each cell begins: across, up from the ground, forward
    A=CH[ch]['ka']['atk']; s=A['s']; F=np.array(BJ[ch]['f']); cp=math.cos(BJ[ch]['p']); yg=192*(.75+(s-1)/2)/s/cp; T=np.r_[0,np.cumsum(A['ms'])]
    return [[round(float(F[i][3]),1),round(float(F[i][4]+yg),1),round(float(F[i][5]),1)] for i in range(a-1,b+1)],[float(T[i]) for i in range(a-1,b+1)]
def go(v):
    O={}
    if v==2: from slash2 import ring; rg=ring(); R2=46
    for ch,k in(('knight_m','m'),('knight_f','f')):
        f='cells%d_%s.pkl'%(v,ch); nm='slash' if v==2 else 'slash3'
        if not os.path.exists(f): print('없음',f); continue
        r=pickle.load(open(f,'rb')); C=r[0]; a,b,tB,step=r[-4:]; n=max(q[1] for q in C)-a+1
        S,pos=sheet(C,4); Image.fromarray(S,'RGBA').save(R+'fx/%s_%s.webp'%(nm,k),quality=86,alpha_quality=90,method=6,exact=False); q=[0]*(8*n*2*6)
        for (d,c,l),p in pos.items(): i=((d*n+c-a)*2+l)*6; q[i:i+6]=nz(p)
        P,T=swing(ch,a,b); O[k]={'a':a,'b':b,'n':n,'t':round(tB,1),'s':round(float(step),1),'q':q,'p':P,'T':T}; print(v,ch,S.shape,n,os.path.getsize(R+'fx/%s_%s.webp'%(nm,k)))
        if v==2:
            D=r[1]; D={q:p for q,p in D.items() if q[1]<a+n}; S,pos=sheet(D,3,rg,1); Image.fromarray(S,'RGB').save(R+'fx/slash_map_%s.webp'%k,lossless=True,quality=90,method=6); d=[0]*(8*n*6)
            for key,p in pos.items():
                if key[0]=='r': continue
                i=(key[0]*n+key[1]-a)*6; d[i:i+6]=nz(p)
            O[k]['d']=d; O['r']=sum([nz((*pos[('r',i)][:4],-R2,-R2)) for i in range(len(rg))],[]); print('  지도',S.shape,os.path.getsize(R+'fx/slash_map_%s.webp'%k))
    json.dump(O,open(R+'fx/%s.json'%('slash' if v==2 else 'slash3'),'w'),separators=(',',':'))
for v in(sys.argv[1] if len(sys.argv)>1 else '23'): go(int(v))
