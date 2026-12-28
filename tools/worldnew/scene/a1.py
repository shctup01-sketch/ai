from kit import *
# 1안 · 하르벤 나루: 강이 굽는 곳의 부두에서 꺾인 계단을 올라 성문으로 들어가는 첫 마을
OUT,SC,SMP=sys.argv[1],float(sys.argv[2]),int(sys.argv[3])
qy=lambda X:-15+.30*X+2.2*np.sin(X/8.5)            # 물가: 강이 휘어 비스듬하다
ty=lambda X:1.2+.16*X+1.6*np.sin(X/7+1)            # 아래 단
uy=lambda X:16.5-.10*X+1.2*np.sin(X/8)             # 윗단
def hf(X,Y):
    n=(fbm(X/9,Y/9,4,1)-.5); q=ss(-.25,.25,Y-qy(X)); wild=np.maximum(ss(10,14,X),ss(-13,-18,X)); beach=ss(-4,4.5,Y-qy(X)+3*n)*3.4-3.2+n*.9*ss(0,5,Y-qy(X)); h=(-3.2+3.2*q)*(1-wild)+beach*wild
    h=h+4.0*ss(-.45,.45,Y-ty(X))+4.6*ss(-.5,.5,Y-uy(X))+ss(uy(X)+4,uy(X)+40,Y)*9
    side=np.maximum(ss(15,30,X+.25*Y-2),ss(17,30,-X+.1*Y)); h=h+side*ss(-9,5,Y-.2*X)*(5+10*rid(X/13,Y/13,3,3)); return np.where(side>.02,strata(h,X,Y,2.0),h)+n*.7*ss(-6,0,Y)
G=Ground(-34,34,-38,50,hf); X,Y=G.X,G.Y; Z=G.z
R1=[(-6,-12.5),(-5.5,-6),(-6.5,-2)]; R2=[(-6.2,4),(-1,7.4),(3.6,10.5),(5.2,13)]; road=np.minimum(np.minimum(pathd(X,Y,R1),pathd(X,Y,R2)),np.minimum(pathd(X,Y,[(5.2,16),(6.6,24),(3,32),(4,46)]),np.minimum(pathd(X,Y,[(-14,-15.5),(-6,-12.5),(3,-11.5),(11,-8.5)]),pathd(X,Y,[(-6.2,4),(-13,6.5)])))); nn=(fbm(X/2,Y/2,3,8)-.5)
rm=1-ss(1.5,3.6,road+nn*2.6); pave=ss(6.5,4.5,Y-qy(X)+nn*3)*ss(0,.4,Y-qy(X))*ss(14,11.5,np.abs(X+1)+nn*3); wet=ss(3.5,.5,Y-qy(X))*.55
G.paint((80,86,56),(100,98,64),(106,101,93),extra=((rm*.9,(124,109,86)),(pave*.92,(120,115,104)),(wet,(68,63,55)),((G.H<-.5)*1.,(74,67,56)))); G.build(); water(-1.15,-60,60,-60,12,(28,50,52))
P=[(x,float(qy(np.array(x)))) for x in np.linspace(-13,11,13)]
for (a,b),(c,d) in zip(P,P[1:]): wall(a,b,c,d,0,.14,.9,DSTONE(),cren=False,name='quay'); SOLID.pop()
def jetty(x,L,a):
    y=float(qy(np.array(x))); B=Mesh(); c,s=math.cos(a),math.sin(a); [B.box(x+c*(i*.52),y+s*(i*.52),-.18,.46,2.6,.14,a,.03) for i in range(int(L/.52))]; [B.prism(x+c*(.8+i*2.5)-s*e*1.25,y+s*(.8+i*2.5)+c*e*1.25,-3.2,.16,.16,3.6+R.uniform(0,.6),8) for i in range(int(L/2.5)) for e in(-1,1)]; B.make('jetty',WOOD(),.02)
jetty(-8.6,9.5,-1.45); jetty(3.8,7.5,-1.2)
boat(-5.4,-22.6,-1.05,7,1.75,7); boat(-12.2,-24,-1.05,5,1.6); boat(7.6,-18.6,-1.05,6,1.95); boat(1.4,-21.5,-1.05,4.4,.7)
def run(f,xs,z,h,t,name,m=None,c=False):
    for a,b in zip(xs,xs[1:]): wall(a,float(f(np.array(a))),b,float(f(np.array(b))),z,h,t,m or STONE(),cren=c,name=name)
run(ty,np.linspace(-15,-8.6,4),0,4.1,1.1,'terrace'); run(ty,np.linspace(-3.8,14,8),0,4.1,1.1,'terrace')
stairs(-6.5,-3.6,0,4.0,4.4,4.4,math.radians(84)); zt=8.6
run(uy,np.linspace(-17,1.2,7),zt,4.8,1.9,'wall',c=True); run(uy,np.linspace(9.0,17,4),zt,4.8,1.9,'wall',c=True)
stairs(4.2,11.0,4.1,8.6,4.2,4.6,math.radians(78)); gy=float(uy(np.array(5.1))); arch(5.1,gy,zt,3.2,4.5,3.0,7.6,7.6,-.08); tower(.6,gy+.6,zt,2.5,11.5,roof=SLATE(),rh=6); tower(9.8,gy-.6,zt,2.2,9.2,roof=SLATE(),rh=5); tower(-11.2,float(uy(np.array(-11.2))),zt,2.2,7.2); tower(16.4,14.6,zt+.6,2.4,6.4,ruin=2)
B=Mesh(); [B.box(3.8+i*.44,gy-1.6,zt+3.0,.12,.12,1.8) for i in range(7)]; B.make('port',IRON(),0)
house(-12.3,-7.6,0,5.0,4.4,5.4,.42,RED()); house(7.4,-4.2,0,6.2,4.4,5.0,-.22,SLATE()); house(-12.2,9.2,4.0,5.6,4.6,5.6,-.24,SLATE()); house(11.9,8.1,4.2,5.0,4.6,6.4,.36,RED()); house(-3.6,11.8,4.1,4.4,3.8,4.6,.20,RED(),chim=False); house(-1.5,-3.4,0,3.4,3.0,3.6,.12,THATCH(),chim=False)
for x,y,w,d,h,a,r in((-7,25,6,5,6,.3,SLATE()),(-1.5,33,6.4,5,7,-.25,RED()),(11.5,24.5,5.6,5,6,-.35,RED()),(10,34,7,5.5,7,.15,SLATE()),(-15,27,5,4.4,5,-.2,SLATE())): house(x,y,Z(x,y),w,d,h,a,r)
def stall(x,y,c,a):
    co,si=math.cos(a),math.sin(a); P=lambda u,v:(x+u*co-v*si,y+u*si+v*co); B=Mesh(); [B.prism(*P(e*1.3,f*.8),0,.07,.07,2.5+.5*(f>0),6) for e in(-1,1) for f in(-1,1)]; B.box(*P(0,-.4),0,2.4,.8,.85,a); B.make('stall',WOOD(),.02); obj('awn',[(*P(-1.6,-1.4),2.35),(*P(1.6,-1.4),2.35),(*P(1.6,1.1),3.1),(*P(-1.6,1.1),3.1)],[(0,1,2,3)],CLOTH(c)); rectfoot('stall',x,y,2.7,1.8,a)
stall(-1.6,-9.6,(116,48,40),.25); stall(2.6,-9.0,(66,84,90),.05); stall(-15.2,-13.0,(146,122,78),.6)
for x,y,n in((-10.9,-14.6,4),(8.2,-9.6,5),(4.6,-12.4,2),(-1.0,-13.6,3)):
    for i in range(n): (crate if R.random()<.55 else barrel)(x+(i%3)*1.12+.2*(i//3),y+(i//3)*1.12+.3*(i%3),0)
torch(-9.3,-3.2,3.2,80); torch(-3.9,-2.6,3.2,80); torch(2.9,gy-1.9,zt+3.0,110); torch(7.2,gy-2.2,zt+3.0,110); torch(-9.9,-16.6,1.9,60); torch(5.4,-12.6,1.9,60); torch(-9.6,5.8,6.8,50); torch(8.6,5.6,6.9,50)
for x,y in((-9.9,-16.4),(5.4,-12.4)): B=Mesh(); B.prism(x,y,0,.09,.07,1.9,6); B.make('lp',WOOD(),0)
banner(.9,gy-3.3,Z(.9,gy-3.3)-.2,9.6,1.3,(44,60,86)); banner(9.0,gy-3.7,Z(9.0,gy-3.7)-.2,9.6,1.3,(44,60,86))
bad=lambda x,y:(-17<x<18 and uy(np.array(x))-3<y<uy(np.array(x))+4) or (abs(x)<13 and y<20)
for i in range(60):
    x=R.choice((-1,1))*R.uniform(13,32); y=R.uniform(-9,38)
    if bad(x,y) or Z(x,y)<.4 or not clear(x,y,1.9): continue
    (rock(x,y,Z(x,y),R.uniform(.8,2.8)) if R.random()<.4 else tree(x,y,Z(x,y),R.uniform(7,11),R.choice(('pine','pine','broad'))))
for x,y in((-15.8,3.2),(14.6,1.2),(-8.6,12.4),(15.6,4.6)): tree(x,y,Z(x,y),R.uniform(5.5,7),'broad')
for i in range(20): x=R.choice((R.uniform(-28,-14),R.uniform(12,26))); y=float(qy(np.array(x)))+R.uniform(-3,3); clear(x,y,1.3) and rock(x,y,Z(x,y),R.uniform(.4,1.4))
hero(-5.4,-6.6,0,4); hero(-9.4,3.6+1.4,4.1,5)
light(3.5,elev=44); shoot(OUT,-1,5.5,5.4,2200,1400,39,SMP,SC,.5)
