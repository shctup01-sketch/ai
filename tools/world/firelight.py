# 불이 둘레 땅에 비춘 빛(bonfire_bake.py, brazier_bake.py 를 끝에 '땅빛'을 붙여 돌린 땅빛.npy) 일곱을 한 장(rpg/fx/firelight.webp)으로: 곱하기용, 밝히기용. 반 크기.   python firelight.py <out> <bz> <rpg>
import sys,json,numpy as np; from PIL import Image,ImageFilter
OUT,BZ,UI=sys.argv[1:4]; K=40.84; SE=.47943; S=[(OUT+'/땅빛.npy',(-220,-130),2.3,4.9)]+[(f'{BZ}/{i}_땅빛.npy',(-140,-80),1.75,3.4) for i in range(6)]
MU=np.array([255,168,96]); DO=np.array([112,70,26]); GM=np.array([255,214,114]); GD=np.array([92,86,24]); L=[]        # 화톳불(0)의 빛은 화로보다 금빛이고 옅다
for n,(f,(x0,y0),half,edge) in enumerate(S):
    a=np.load(f).astype(float); H,W=a.shape; X,Y=np.meshgrid((np.arange(W)+.5+x0)/K,(np.arange(H)+.5+y0)/K/SE); d=np.hypot(X,Y); an=np.arctan2(Y,X); R=np.random.default_rng(30+n)
    h=1.3 if n==0 else 1.9; free=h/(h*h+d*d)**1.5; m=(d>half)&(d<half*1.6); free*=np.median(a[m]/free[m]); lit=np.asarray(Image.fromarray(((a/free).clip(0,1.3)/1.3*255).astype('u1')).filter(ImageFilter.GaussianBlur(9 if n else 6))).astype(float)/255*1.3    # 장작, 돌, 그릇이 가린 만큼(불길이 흔들려 그늘은 번져 있다)
    wob=1+sum(R.uniform(.02,.045)*np.sin(k*an+R.uniform(0,6.28)) for k in(1,2,3,5)); g=sum(np.asarray(Image.fromarray((R.random((int(H/c/SE*.5)+3,int(W/c)+3))*255).astype('u1')).resize((W,H),Image.BICUBIC)).astype(float)/255*q for c,q in((52,.5),(24,.3),(11,.2))); D=d*wob                                              # 가장자리는 둥글지 않다
    fall=1/(1+(D/half)**2.6); w=((edge-D)/(edge*.6)).clip(0,1); I=fall*w*w*(3-2*w)*(.52+.48*lit.clip(0,1))*(.72+.56*(g-.5)+.14); I=(I*1.75).clip(0,1)*(.8 if n==0 else .66); I=np.asarray(Image.fromarray((I*255).astype('u1')).resize((W//2,H//2),Image.BOX)).astype(float)/255
    ys,xs=np.where(I>.012); b=(xs.min(),ys.min(),xs.max()+1,ys.max()+1); I=I[b[1]:b[3],b[0]:b[2]]; L.append((I,x0/2+b[0],y0/2+b[1])); print(n,I.shape,round(float(I.max()),2))
Wd=max(l[0].shape[1] for l in L)*2+6; x=y=h=0; pos=[]; items=[(n,k) for n in range(7) for k in(0,1)]
for n,k in items:
    H,W=L[n][0].shape
    if x+W+2>Wd: x=0; y+=h+2; h=0
    pos.append((x+1,y+1)); x+=W+2; h=max(h,H)
P=np.zeros((y+h+2,Wd,4),'u1')
for (n,k),(x,y) in zip(items,pos): I=L[n][0]; c=((MU,DO) if n else (GM,GD))[k]; P[y:y+I.shape[0],x:x+I.shape[1],:3]=c; P[y:y+I.shape[0],x:x+I.shape[1],3]=(I*255+.5)
Image.fromarray(P).save(UI+'/fx/firelight.webp',quality=90,alpha_quality=92,method=6,exact=True)
R=[[*map(int,(*pos[2*n],L[n][0].shape[1],L[n][0].shape[0],*pos[2*n+1])),L[n][1],L[n][2]] for n in range(7)]; import os; print(P.shape,os.path.getsize(UI+'/fx/firelight.webp')); print('BFL',json.dumps([[int(v) if v==int(v) else v for v in r] for r in R],separators=(', ',': ')))
