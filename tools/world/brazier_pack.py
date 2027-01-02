# 길가의 쇠화로 여섯을 한 장(rpg/world/p899.webp)으로: 몸, 불빛만 받은 몸(더하기), 그늘(반 크기), 재와 그을음, 불꽃 14장. 자리표는 index.html의 BFB로 찍는다
import sys,json,numpy as np; from PIL import Image,ImageFilter
H=sys.argv[1]; UI=sys.argv[2]; ASH=sys.argv[3]; sys.path.insert(0,UI+'/../tools/world'); import flame
SH=.88; K=40.84; SE=.47943; Z=json.load(open(H+'/칸.json',encoding='utf-8')); x0,x1,y0,y1=Z['몸']; X0,X1,Y0,Y1=Z['그늘']; P=[]
def add(im,dx,dy): P.append([im,dx,dy]); return len(P)-1
def crop(a,ox,oy,t=10):
    b=a.getchannel('A').point(lambda v:0 if v<t else 255).getbbox(); return add(a.crop(b),ox+b[0],oy+b[1])
def half(n): return np.asarray(Image.open(f'{H}/{n}').convert('RGBa').resize((x1-x0,y1-y0),Image.LANCZOS)).astype(float)/255
un=lambda a:Image.fromarray((np.dstack([a[...,:3]/np.maximum(a[...,3:],1e-4),a[...,3:]]).clip(0,1)*255+.5).astype('u1'))
T=Image.open(ASH).convert('RGBa'); T=T.resize((T.width,round(T.height/SE)),Image.BICUBIC); V=[]
for i in range(6):
    b=crop(un(half(f'{i}_색.png')),x0,y0); l=half(f'{i}_빛.png')[...,:3]; l=np.maximum(l-.015,0); a=l.max(2,keepdims=True); g=crop(un(np.dstack([l,a])),x0,y0,8)
    s=Image.fromarray((SH*(1-np.load(f'{H}/{i}_그늘.npy')).clip(0,1)*255).astype('u1')).resize(((X1-X0)//2,(Y1-Y0)//2),Image.BOX); q=Image.new('RGBA',s.size,(0,0,0,0)); q.putalpha(s); sh=crop(q,X0/2,Y0/2); P[sh][1]*=2; P[sh][2]*=2
    t=T.rotate(23+i*61,Image.BICUBIC,expand=True); w=(1.75+.12*((i*5)%4)); f=K*w*2.35/T.width; t=t.resize((round(t.width*f),round(t.height*f*SE)),Image.LANCZOS); n=np.asarray(t).astype(float)/255; al=Image.fromarray((n[...,3]*255).astype('u1')); so=np.asarray(al.filter(ImageFilter.GaussianBlur(3.2))).astype(float)/255; so=(so*1.25).clip(0,1)*(.55+.45*n[...,3]); k=.78*so; base=np.dstack([np.full(k.shape,.055)*k,np.full(k.shape,.045)*k,np.full(k.shape,.037)*k,k]); m=n*1.0; o=m+base*(1-m[...,3:]); gr=crop(un(o),-t.width/2,-t.height/2+2,6)
    V.append([b,g,sh,gr,i])
fr,pd=flame.frames(UI,1.24,K,high=1.1,shine=.25); fr=np.asarray(fr); print('불꽃',fr.shape,pd); U=fr[...,3].max(0); ys,xs=np.where(U>6); bx=(xs.min(),ys.min(),xs.max()+1,ys.max()+1); FL=[add(Image.fromarray(a[bx[1]:bx[3],bx[0]:bx[2]].astype('u1')),bx[0]-fr.shape[2]/2,bx[1]-(fr.shape[1]-pd)) for a in fr]
W=512; x=y=h=0; pos={}
for j in sorted(range(len(P)),key=lambda j:-P[j][0].height):
    w_,h_=P[j][0].size
    if x+w_+2>W: x=0; y+=h+2; h=0
    pos[j]=(x+1,y+1); x+=w_+2; h=max(h,h_)
S=Image.new('RGBA',(W,y+h+2),(0,0,0,0)); R=lambda j:[*pos[j],*P[j][0].size,round(float(P[j][1]),1),round(float(P[j][2]),1)]
for j,q in pos.items(): S.paste(P[j][0],q)
S.save(UI+'/world/p899.webp',quality=88,alpha_quality=92,method=6); import os; print('장',S.size,os.path.getsize(UI+'/world/p899.webp'))
out=dict(v=[[R(b),R(g),R(s),R(r),[round(Z['불'][str(i)][0],1),round(Z['불'][str(i)][1],1),round(Z['불'][str(i)][3],2)]] for b,g,s,r,i in V],f=[R(j) for j in FL]); print(json.dumps(out,separators=(',',':'))); json.dump(out,open(H+'/bfb.json','w'),separators=(',',':'))
C=Image.new('RGBA',(6*360,620),(74,78,62,255))
for i,(b,g,s,r,fi) in enumerate(out['v']):
    for lit in(0,1):
        c=Image.new('RGBA',(180,150),(74,78,62,255)); ox,oy=90,110; p=lambda q,f=1:(S.crop((q[0],q[1],q[0]+q[2],q[1]+q[3])).resize((q[2]*f,q[3]*f)),(round(ox+q[4]),round(oy+q[5])))
        for q,f in((r,1),(s,2),(b,1)): im,at=p(q,f); c.alpha_composite(im,(max(0,at[0]),max(0,at[1])))
        if lit: q=out['f'][(i*3)%14]; im=S.crop((q[0],q[1],q[0]+q[2],q[1]+q[3])); c.alpha_composite(im,(max(0,round(ox+q[4]+fi[0])),max(0,round(oy+q[5]+fi[1]+5))))
        C.paste(c.resize((360,300),3),(i*360,lit*305))
C.convert('RGB').save(H+'/see2.png')
