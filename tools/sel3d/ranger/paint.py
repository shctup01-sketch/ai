# the ranger's face, painted by hand in millimetres: face_c.png (1024, 150 mm wide, middle at x 0, y 1550)
import numpy as np, math
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage as ndi
import os; DIR=os.environ['RANGER']+'/'; SKIN=os.environ.get('SKIN','')+'/'; D=DIR; N=2048; W=150.; K=N/W; CY=1550.; rng=np.random.default_rng(5)
yy,xx=np.mgrid[0:N,0:N]; X=(xx+.5)/K-W/2; Y=CY+W/2-(yy+.5)/K; px=lambda p:[((x+W/2)*K,(CY+W/2-y)*K) for x,y in p]
g=lambda a,s:ndi.gaussian_filter(a,s*K); bl=lambda x,y,rx,ry:np.exp(-((X-x)/rx)**2-((Y-y)/ry)**2)
def poly(p,soft=.12): i=Image.new('L',(N,N)); ImageDraw.Draw(i).polygon(px(p),fill=255); return g(np.asarray(i)/255.,soft)
def stroke(p,w,soft=.1):   # tapered line: p points, w widths in mm
    i=Image.new('L',(N,N)); d=ImageDraw.Draw(i); q=px(p); n=len(q); w=np.interp(np.linspace(0,1,n),np.linspace(0,1,len(w)),w)
    for k in range(n-1):
        for t in np.linspace(0,1,14): r=max(.35,(w[k]+(w[k+1]-w[k])*t)*K/2); x=q[k][0]+(q[k+1][0]-q[k][0])*t; y=q[k][1]+(q[k+1][1]-q[k][1])*t; d.ellipse([x-r,y-r,x+r,y+r],fill=255)
    return g(np.asarray(i)/255.,soft)
def curve(P,n=40):   # Catmull-Rom
    P=[np.array(p,float) for p in P]; P=[2*P[0]-P[1]]+P+[2*P[-1]-P[-2]]; o=[]
    for k in range(1,len(P)-2):
        for t in np.linspace(0,1,n//(len(P)-3)+2)[:-1]: a,b,c,d=P[k-1:k+3]; o.append(.5*((2*b)+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3))
    return o+[P[-2]]
C=np.zeros((N,N,3))+np.array([236,203,193.]); on=lambda k,col,a=1.:C.__setitem__(slice(None),C*(1-(k*a)[...,None])+np.array(col,float)*(k*a)[...,None])
tint=lambda k,m:C.__setitem__(slice(None),C*(1+k[...,None]*(np.array(m)-1)))
ax=np.abs(X); sym=lambda x,y,rx,ry:bl(x,y,rx,ry)+bl(-x,y,rx,ry)
tint(sym(34,1541,18,13),[1.0,.925,.925]); tint(bl(0,1533,9,8),[1.0,.93,.925]); tint(bl(0,1594,34,18),[1.03,1.035,1.03]); tint(bl(0,1550,4,14),[1.03,1.035,1.035]); tint(np.clip((1500-Y)/16,0,1),[.95,.9,.89]); tint(np.clip((ax-40)/16,0,1),[.93,.87,.86]); tint(bl(0,1503.6,11,2.6),[.95,.88,.87]); tint(sym(9.5,1535,3.2,6),[.96,.89,.88])
C*=1+(g(rng.standard_normal((N,N)),.5)*K*.5*.012)[...,None]
# nose: wings and nostrils
on(sum(stroke(curve([(s*4.1,1526.4),(s*6.2,1527.2),(s*7.6,1526.2)]),[.7,1.5,.5],.28) for s in(1,-1)),[120,62,58],.62); tint(bl(0,1524.6,9,1.9),[.93,.83,.82]); on(sum(stroke(curve([(s*8.6,1526.4),(s*10.1,1529),(s*9.5,1532.4)]),[.4,.7,.2],.45) for s in(1,-1)),[186,122,116],.5)
# lips
cu=curve([(-19,1511.3),(-12,1514.4),(-4.6,1517.3),(0,1515.9),(4.6,1517.3),(12,1514.4),(19,1511.3)]); mid=curve([(19,1511.3),(12,1510.9),(5,1511.5),(0,1510.7),(-5,1511.5),(-12,1510.9),(-19,1511.3)]); lo=curve([(19,1511.3),(12,1506.4),(5,1503.6),(0,1503.2),(-5,1503.6),(-12,1506.4),(-19,1511.3)])
on(poly(cu+mid,.4),[190,104,104],.82); on(poly(mid[::-1]+lo,.5),[208,126,124],.82); tint(poly(mid[::-1]+lo,.4)*np.clip((1506-Y)/3,0,1),[.9,.82,.82]); on(bl(-1,1507.4,7,1.3)*.5+bl(3,1507.8,2.4,.7)*.3,[250,205,200],.62); on(stroke(mid,[.5]+[.8]*(len(mid)-2)+[.5],.14),[112,38,44],.85); on(sum(bl(s*19.4,1511.2,1.3,1.1) for s in(1,-1)),[150,78,76],.5); tint(bl(0,1519.5,2.2,2.6),[.965,.92,.915])
for s in (1,-1):
    f=lambda P:[(s*x,y) for x,y in P]
    # socket: warm shade over the lid and round the outer corner
    tint(bl(s*33,1572.5,15,4.6),[.86,.71,.71]); tint(bl(s*44,1567.5,6.5,4.6),[.82,.66,.67]); tint(bl(s*32,1559.4,12,2.4),[.95,.86,.86]); tint(bl(s*17.5,1566,3.6,5),[.93,.84,.83])
    top=curve(f([(18.2,1562.9),(23,1567.6),(30,1571.0),(37.5,1570.8),(45.8,1567.2)])); bot=curve(f([(45.8,1567.2),(40,1562.6),(32.5,1560.8),(25,1561.2),(18.2,1562.9)])); E=poly(top+bot,.1)
    I0=C.copy(); on(E,[226,214,210]); tint(E*np.clip(1-np.hypot((X-s*32)/11,(Y-1564)/6.5)*.0,0,1)*np.clip((Y-1565.2)/6,0,1),[.62,.55,.57]); tint(E*np.clip((np.abs(X-s*32)-9)/6,0,1),[.88,.76,.75])
    cx,cy,R=s*31.8,1566.3,6.1; r=np.hypot(X-cx,Y-cy); an=np.arctan2(Y-cy,X-cx); ir=g((r<R)*1.,.12)*E; fib=.5+.5*np.interp((an+np.pi)/(2*np.pi)*180,np.arange(181),rng.random(181))
    ic=np.stack([np.interp(r/R,[0,.38,.62,.85,1],v) for v in ([112,112,86,54,24],[96,112,92,62,28],[58,66,62,46,26])],2)*(.62+.5*fib)[...,None]; ic*=(1.28-.75*np.clip((Y-cy+3.2)/7.5,0,1))[...,None]
    C[:]=C*(1-ir[...,None])+ic*ir[...,None]; on(g((r<2.35)*1.,.12)*E,[14,12,13]); on(g((np.hypot((X-cx+2.0),(Y-cy-2.0))<1.25)*1.,.13)*E,[255,253,248],.96); on(g((np.hypot((X-cx-2.2),(Y-cy+2.3))<.7)*1.,.2)*E,[214,226,206],.5); on(bl(cx,cy-3.4,3.4,1.5)*E,[150,168,120],.4)
    on(bl(s*19.6,1563.3,1.5,1.0)*E,[214,140,136],.8)
    # lids, lashes
    on(stroke(curve(f([(20,1568.6),(26,1573.2),(33,1575.2),(41,1573.6),(47,1569.6)])),[.2]+[.75]*41+[.25],.3),[120,70,66],.62)
    n=len(top); on(stroke(top+[np.array(p) for p in f([(47.6,1567.7),(48.9,1568.6)])],list(np.interp(np.linspace(0,1,n),[0,.2,.6,1],[.35,.75,1.2,1.35]))+[1.0,.15],.12),[38,22,22],.97)
    for t in np.linspace(.22,1,17): p=top[int(t*(n-1))]; l=1.3+2.3*t; a=math.radians(100-62*t); on(stroke([(p[0],p[1]),(p[0]+s*l*.55*math.cos(a+.25),p[1]+l*.5*math.sin(a+.25)),(p[0]+s*l*math.cos(a),p[1]+l*math.sin(a))],[.5,.3,.06],.07),[36,22,22],.85)
    on(stroke(bot,[.55]+[.35]*(len(bot)-2)+[.15],.18),[112,62,60],.72)
    for t in np.linspace(.04,.6,10): p=bot[int(t*(len(bot)-1))]; on(stroke([(p[0],p[1]),(p[0]+s*.5*(1.2-t),p[1]-1.15)],[.26,.05],.08),[84,48,46],.5)
    # brow, hair by hair
    B=curve(f([(12.6,1577.0),(20,1580.6),(30,1583.4),(39,1583.2),(49.5,1578.6)])); on(stroke(B,list(np.interp(np.linspace(0,1,len(B)),[0,.12,.45,1],[1.8,3.4,3.2,.5])),.6),[92,62,55],.72)
    for t in np.linspace(0,.97,70): p=B[int(t*(len(B)-1))]; h=np.interp(t,[0,.12,.45,1],[1.5,2.4,2.2,.5]); o=(rng.random()-.62)*h; a=math.radians(np.interp(t,[0,.3,1],[72,34,-14])+rng.normal()*7); l=2.3*(1-.35*t); on(stroke([(p[0],p[1]+o),(p[0]+s*l*math.cos(a),p[1]+o+l*math.sin(a))],[.34,.08],.06),[66,42,38],.62)
im=Image.fromarray(C.clip(0,255).astype('uint8')).resize((1024,1024),Image.LANCZOS); im.save(D+'face_c.png'); im.crop((80,150,944,1014)).save(DIR+'look.png')
