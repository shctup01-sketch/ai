import sys,pickle,math,numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageFilter
from scipy import ndimage as ndi
nm,title,sub,out=sys.argv[1:5]
d=pickle.load(open(nm+'.pkl','rb')); z=np.load(nm+'.npz'); P=d['plan']; im=Image.open(nm+'_relief.png').convert('RGB'); k=im.width/d['W']; S=im.width/1800
F=lambda b,s:ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-%s.ttc'%('Bold' if b else 'Regular'),int(s*S),index=1)
g=ImageDraw.Draw(im,'RGBA'); site={a:(x*k,y*k) for a,(x,y) in P['sites']}
def dash(p,w,col,on,off):
    p=np.asarray(p,float); L=np.r_[0,np.cumsum(np.hypot(*np.diff(p,axis=0).T))]; t=0
    while t<L[-1]:
        q=np.linspace(t,min(t+on,L[-1]),6); a=[(np.interp(v,L,p[:,0]),np.interp(v,L,p[:,1])) for v in q]; g.line(a,fill=col,width=w,joint='curve'); t+=on+off
sea_=~z['land']; WA=z['water']; CS=d['W']/WA.shape[1]; SN={tuple(v):n for n,v in P['sites']}
def cells(p): q=np.asarray(p)/k/CS; return np.clip(q[:,1].astype(int),0,WA.shape[0]-1),np.clip(q[:,0].astype(int),0,WA.shape[1]-1)
def runs(m):
    m=np.r_[False,m,False].astype(int); e=np.diff(m); return list(zip(np.where(e==1)[0],np.where(e==-1)[0]))
def arc(a,b,via=None):
    a,b=np.array(a),np.array(b);
    if via is not None: t=np.linspace(0,1,400)[:,None]; return (1-t)**2*a+2*t*(1-t)*np.array(via)+t*t*b
    n=np.array([-(b-a)[1],(b-a)[0]])*.12; t=np.linspace(0,1,400)[:,None]; return (1-t)**2*a+2*t*(1-t)*((a+b)/2+n)+t*t*b
seen=set(); BR=[]
for a,b in P.get('sea',[]):
    via=P.get('bend',{}).get((SN.get(tuple(a)),SN.get(tuple(b)))); p=arc(np.array(a)*k,np.array(b)*k,None if via is None else np.array(via)*k); br=any({tuple(a),tuple(b)}=={dict(P['sites'])[x],dict(P['sites'])[y]} for x,y in P.get('bridges',[]))
    if br: g.line([tuple(q) for q in p],fill=(30,24,20,255),width=int(17*S)); g.line([tuple(q) for q in p],fill=(196,182,156,255),width=int(10*S))
    else:      # a boat goes over water only, from pier to pier
        for i0,i1 in runs(sea_[cells(p)]):
            if i1-i0<12: continue
            q=p[i0:i1]; dash(q,int(5*S),(235,240,245,240),14*S,13*S)
            for e in(q[0],q[-1]): g.ellipse([e[0]-8*S,e[1]-8*S,e[0]+8*S,e[1]+8*S],fill=(235,240,245,255),outline=(30,24,20,255),width=int(3*S))
for kind,p in d['route']:
    key=tuple(np.round([*p[0],*p[-1]]).astype(int)); rk=key[2:]+key[:2]
    if key in seen or rk in seen or kind=='sea': continue
    seen.add(key); p=np.c_[ndi.gaussian_filter1d(p[:,0],2,mode='nearest'),ndi.gaussian_filter1d(p[:,1],2,mode='nearest')]*k; dash(p,int(9*S),(30,18,8,170),22*S,16*S); dash(p,int(6*S),(255,214,96,255),22*S,16*S)
    u=np.linspace(0,len(p)-1,len(p)*4); q=np.c_[np.interp(u,np.arange(len(p)),p[:,0]),np.interp(u,np.arange(len(p)),p[:,1])]; w=WA[cells(q)]; w=((w==1)|(w==3))&~sea_[cells(q)]
    for i0,i1 in runs(w):      # where the road meets a river or lava there is a bridge
        if i1-i0>=6: c=[tuple(v) for v in q[max(0,i0-5):i1+5]]; g.line(c,fill=(30,24,20,255),width=int(19*S)); g.line(c,fill=(206,192,166,255),width=int(12*S)); BR.append(1)
def text(x,y,s,f,fill,anchor='mm',sw=5): g.text((x,y),s,font=f,fill=fill,anchor=anchor,stroke_width=int(sw*S),stroke_fill=(16,14,18,235))
def shadow(f): f()
def town(x,y):
    r=17*S; g.polygon([(x-r,y+r),(x-r,y-r*.1),(x,y-r*1.05),(x+r,y-r*.1),(x+r,y+r)],fill=(250,240,214,255),outline=(30,24,20,255),width=int(4*S)); g.rectangle([x-r*.28,y+r*.25,x+r*.28,y+r],fill=(90,60,40,255))
def castle(x,y):
    r=19*S; q=[(-1,1),(-1,-1),(-.6,-1),(-.6,-.55),(-.2,-.55),(-.2,-1),(.2,-1),(.2,-.55),(.6,-.55),(.6,-1),(1,-1),(1,1)]; g.polygon([(x+a*r,y+b*r) for a,b in q],fill=(236,196,92,255),outline=(30,24,20,255),width=int(4*S))
def boss(x,y):
    r=17*S; g.ellipse([x-r,y-r,x+r,y+r],fill=(176,32,28,255),outline=(255,232,200,255),width=int(4*S)); 
    for e in(-1,1): g.ellipse([x+e*r*.4-r*.22,y-r*.3,x+e*r*.4+r*.22,y+r*.14],fill=(255,240,220,255))
    g.rectangle([x-r*.35,y+r*.34,x+r*.35,y+r*.56],fill=(255,240,220,255))
def dun(x,y):
    r=16*S; g.pieslice([x-r,y-r,x+r,y+r],180,360,fill=(40,34,48,255),outline=(214,206,232,255),width=int(4*S)); g.rectangle([x-r,y-1,x+r,y+r*.8],fill=(40,34,48,255)); g.line([(x-r,y),(x-r,y+r*.8),(x+r,y+r*.8),(x+r,y)],fill=(214,206,232,255),width=int(4*S))
f1,f2,f3=F(1,45),F(1,34),F(1,32)
def shot(x,y,s):      # a small picture frame: the view drawing shows this spot
    r=20*S; g.rounded_rectangle([x-r,y-r*.8,x+r,y+r*.8],5*S,fill=(120,214,255,255),outline=(14,22,30,255),width=int(4*S)); g.polygon([(x-r*.7,y+r*.5),(x-r*.2,y-r*.25),(x+r*.15,y+r*.2),(x+r*.35,y),(x+r*.7,y+r*.5)],fill=(14,40,60,255))
order=sorted(P['regions'],key=lambda r:(int(r['lv'].split('~')[0]),int(r['lv'].split('~')[-1])))
L=P['label']; box=[]
def hit(b): return sum(max(0,min(b[2],c[2])-max(b[0],c[0]))*max(0,min(b[3],c[3])-max(b[1],c[1])) for c in box)
for l_ in ('dungeons','bosses'):
    for x,y in P.get(l_,[]): box.append((x*k-24*S,y*k-24*S,x*k+24*S,y*k+24*S))
TL={}
for a,(x,y) in site.items():
    if a in P['towns']+P['castles']: box.append((x-24*S,y-24*S,x+24*S,y+24*S))
SH=[]
for a,(x,y) in P.get('shots',[]):      # beside the spot, never on another sign
    best=None
    for rad in range(0,130,8):
        for t in np.arange(0,2*math.pi,.4 if rad else 9):
            c=(x*k+math.cos(t)*rad*S-24*S,y*k+math.sin(t)*rad*S-20*S,x*k+math.cos(t)*rad*S+24*S,y*k+math.sin(t)*rad*S+20*S); v=hit(c)
            if best is None or v<best[0]: best=(v,c)
        if best[0]==0: break
    SH.append(best[1]); box.append(best[1])
for a,(x,y) in site.items():
    if a not in P['towns']+P['castles']: continue
    w=g.textlength(a,font=f3)/2+7*S; h=22*S; best=None
    for dx,dy in((0,42),(0,-44),(w+30*S,0),(-w-30*S,0),(w*.6,46),(-w*.6,46),(w*.6,-46),(-w*.6,-46)):
        dy=dy*S if abs(dy)>1 else dy; c=(x+dx-w,y+dy-h,x+dx+w,y+dy+h); v=hit(c)
        if best is None or v<best[0]: best=(v,x+dx,y+dy,c)
    TL[a]=best[1:3]; box.append(best[3])
bad=0
for r in order:
    x0,y0=np.array(L[r['n']])*k; w=max(g.textlength(r['n'],font=f1),g.textlength('Lv '+r['lv'],font=f2)+28*S)/2+8*S; best=None
    for rad in np.arange(0,230,14):
        for t in np.arange(0,2*math.pi,.4 if rad else 9):
            x,y=x0+math.cos(t)*rad*S,y0+math.sin(t)*rad*S; c=(x-w,y-30*S,x+w,y+74*S)
            if c[0]<4 or c[2]>im.width-4 or c[1]<4 or c[3]>im.height-4: continue
            v=hit(c)
            if best is None or v<best[0]-1: best=(v,x,y,c)
        if best and best[0]==0: break
    bad+=best[0]>0; box.append(best[3]); x,y=best[1:3]
    text(x,y,r['n'],f1,(255,255,255,255),sw=6); lv='Lv '+r['lv']; w2=g.textlength(lv,font=f2)
    lo=int(r['lv'].split('~')[0]); t=min(1,lo/66); c=tuple(int(a+(b-a)*t) for a,b in zip((62,124,60),(158,36,40))); y2=y+48*S; g.rounded_rectangle([x-w2/2-14*S,y2-21*S,x+w2/2+14*S,y2+23*S],10*S,fill=c+(235,),outline=(255,255,255,200),width=int(2*S)); g.text((x,y2),lv,font=f2,fill=(255,255,255,255),anchor='mm')
print('labels that overlap',bad)
for x,y in P.get('dungeons',[]): dun(x*k,y*k)
for c in SH: shot((c[0]+c[2])/2,(c[1]+c[3])/2,'')
for x,y in P.get('bosses',[]): boss(x*k,y*k)
for a,(x,y) in site.items():
    if a in P['towns']: town(x,y); text(*TL[a],a,f3,(255,236,190,255),sw=5)
    if a in P['castles']: castle(x,y); text(*TL[a],a,f3,(255,222,130,255),sw=5)
# title above and key below
hd,ft=int(190*S),int(150*S); o=Image.new('RGB',(im.width,im.height+hd+ft),(24,24,30)); o.paste(im,(0,hd)); g=ImageDraw.Draw(o,'RGBA'); g.text((44*S,62*S),title,font=F(1,66),fill=(255,255,255),anchor='lm'); g.text((46*S,136*S),sub,font=F(0,40),fill=(214,214,222),anchor='lm')
y=hd+im.height+ft/2; x=60*S
for fn,t in((town,'마을'),(castle,'성'),(boss,'야외 보스'),(dun,'던전 입구'),(None,'레벨 오르는 길')) + (((1,'배'),(2,'다리')) if P.get('bridges') or BR else ((1,'배'),)) + ((3,'그림 자리'),):
    if fn is None: dash([(x-10*S,y),(x+70*S,y)],int(7*S),(255,214,96,255),20*S,12*S); x+=60*S
    elif fn==1: dash([(x-10*S,y),(x+70*S,y)],int(6*S),(235,240,245,255),14*S,12*S); x+=60*S
    elif fn==3: shot(x,y,''); x+=6*S
    elif fn==2: g.line([(x-10*S,y),(x+60*S,y)],fill=(196,182,156,255),width=int(11*S)); x+=50*S
    else: fn(x,y)
    g.text((x+32*S,y),t,font=F(0,36),fill=(240,240,240),anchor='lm'); x+=32*S+g.textlength(t,font=F(0,36))+44*S
o.save(out,quality=90); print(o.size,out)
