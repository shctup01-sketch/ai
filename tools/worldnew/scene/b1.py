from kit import *
# 2안 · 하르벤 성: 화산 중턱으로 오르는 단 하나의 목을 막은 성벽. 길이 두 번 꺾여 성문으로 올라간다
OUT,SC,SMP=sys.argv[1],float(sys.argv[2]),int(sys.argv[3])
wy=lambda X:9.5-.012*X**2+1.4*np.sin(X/6)
def hf(X,Y):
    n=fbm(X/9,Y/9,4,1)-.5; r=rid(X/9,Y/9,4,2); h=1.0+n*2+ss(-14,14,Y)*5.5; l=ss(8,22,-X-.25*Y+3*n); q=ss(9,22,X-.35*Y+3*n); s=np.maximum(l,q); h=h+s*(9+9*r)*ss(-26,-2,Y)
    m=ss(-1.1,1.1,Y-(-3.5+.5*X)+(r-.5)*2)*ss(-13,-9,X)*ss(9,5,X)*0; return strata(h+m,X,Y,2.2,.85)
G=Ground(-36,36,-34,52,hf); X,Y=G.X,G.Y
road=[(4,-30),(6,-20),(1,-13),(-6,-9),(-7.5,-3),(-1,.5),(1.5,5),(1.5,14),(3,24),(-2,34),(0,50)]; rd=pathd(X,Y,road); k=1-ss(3.2,6.5,rd)
from scipy import ndimage as ndi
H0=ndi.gaussian_filter(G.H,9); base=1.0+ss(-14,14,Y)*5.5; G.H=(G.H*(1-k)+base*k).astype(np.float32); p=ss(16,11,np.abs(X))*np.exp(-((Y-wy(X))/5.5)**4); G.H=(G.H*(1-p*(G.H<11))+6.2*p*(G.H<11)).astype(np.float32); gy,gx=np.gradient(G.H,G.step); G.S=np.hypot(gx,gy); Z=G.z
nn=fbm(X/2,Y/2,3,8)-.5; rm=1-ss(1.8,4.0,rd+nn*2.6); rut=np.exp(-((rd-.85)/.28)**2)*rm
G.paint((78,76,58),(96,90,66),(82,76,74),extra=((ss(.5,.7,fbm(X/7,Y/7,4,9))*.7*ss(-10,10,Y),(74,68,66)),(rm*.95,(118,102,84)),(rut*.45,(70,60,52)))); G.build()
zt=6.0; wall_m=STONE()
def run(xs,h=6.4):
    for a,b in zip(xs,xs[1:]): wall(a,float(wy(np.array(a))),b,float(wy(np.array(b))),zt,h,2.4,wall_m)
run(np.linspace(-17,-3.0,6)); run(np.linspace(6.0,18,5)); gy_=float(wy(np.array(1.5)))
arch(1.5,gy_,zt,3.6,5.0,4.2,9.0,9.0,.02,wall_m); tower(-4.3,gy_-.5,zt,2.9,12.5,roof=SLATE(),rh=6.5); tower(7.3,gy_-.4,zt,2.9,12.5,roof=SLATE(),rh=6.5); tower(-15.4,float(wy(np.array(-15.4)))-.4,zt,2.5,9.0); tower(16.6,float(wy(np.array(16.6)))-.4,zt,2.5,9.4,ruin=2.4)
B=Mesh(); [B.box(-.05+i*.44,gy_-2.2,zt+3.2,.13,.13,2.0) for i in range(8)]; B.make('port',IRON(),0)
# 성 안: 본채와 훈련장
arch(-7.5,25,Z(-7.5,25),2.4,3.6,8,8.5,13,.1,wall_m); tower(-14.5,27,Z(-14.5,27),3.0,15,roof=SLATE(),rh=7); house(9.5,21.5,Z(9.5,21.5),7,5,5.5,-.25,SLATE()); house(13,30,Z(13,30),6,5,6,.2,SLATE())
# 성 앞: 지난 싸움의 자리
B=Mesh(); 
for i in range(13):
    x=-9.6+i*.7+R.uniform(-.2,.2); y=-6.6+.10*i; rectfoot('stake',x,y-.6,.5,1.4,0,True); 
    if -7.2<x<-4.2 or not -9.2<x<-1: continue
    z=Z(x,y); a=.7
    for e in(-1,1): B.add([(x-.09,y,z-.3),(x+.09,y,z-.3),(x+e*.5+.05,y-1.3,z+1.9),(x+e*.5-.05,y-1.3,z+1.9)],[(0,1,2,3)]); B.prism(x+e*.1,y,z-.3,.10,.02,2.2,5)
B.make('stakes',WOOD(),0); 
def cart(x,y,a,broken=False):
    z=Z(x,y); c,s=math.cos(a),math.sin(a); P=lambda u,v:(x+u*c-v*s,y+u*s+v*c); B=Mesh(); B.box(x,y,z+.75,3.2,1.6,.16,a); [B.box(*P(0,e*.8),z+.75,3.2,.1,.75,a) for e in(-1,1)]; B.make('cart',WOOD(),.02)
    for e in(-1,1):
        bpy.ops.mesh.primitive_torus_add(major_radius=.72,minor_radius=.10,major_segments=18,minor_segments=6,location=(*P(-.4,e*1.0),z+.72),rotation=(math.pi/2,0,a)); bpy.context.object.data.materials.append(WOOD())
    rectfoot('cart',x,y,3.3,2.2,a)
cart(6.6,-6.2,.5); cart(-3.2,-13.6,-.5)
for x,y in((8.2,-8.6),(9.3,-8.0),(6.9,-9.4),(-5.6,-14.4)): crate(x,y,Z(x,y))
rubble(G,15.8,6.0,3.6,34,wall_m,(.3,1.2)); rubble(G,6,-3,4,10,wall_m,(.15,.5))
for x in(-2.2,5.2): banner(x,gy_-4.2,Z(x,gy_-4.2),6.4,1.5,(124,38,32))
torch(-1.0,gy_-2.6,zt+3.2,140); torch(4.0,gy_-2.6,zt+3.2,140); brazier(-3.6,1.6,Z(-3.6,1.6),150); brazier(5.2,2.6,Z(5.2,2.6),150)
torch(-4.3,gy_-3.4,zt+7,70); torch(7.3,gy_-3.3,zt+7,70)
for i in range(110):
    x=R.uniform(-31,31); y=R.uniform(-24,36); q=float(rd[int((y+34)/.22),int((x+36)/.22)])
    if q<5 or (abs(x)<19 and abs(y-float(wy(np.array(x))))<4.5) or not clear(x,y,1.9): continue
    if abs(x)<9 and y<8 and R.random()<.75: continue
    rock(x,y,Z(x,y),R.uniform(.7,2.6)) if R.random()<.45 else tree(x,y,Z(x,y),R.uniform(6,10),R.choice(('pine','pine','dead')))
hero(-6.7,-6.2,Z(-6.7,-6.2),4); hero(.6,1.6,Z(.6,1.6),4); hero(2.8,-1.2,Z(2.8,-1.2),3)
light(3.6,sky=(.50,.55,.68),elev=44,suncol=(1,.83,.62)); shoot(OUT,0,4.6,6.6,2200,1400,37,SMP,SC,.6)
