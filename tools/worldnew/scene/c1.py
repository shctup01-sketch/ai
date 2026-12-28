from kit import *
# 3안 · 썰물 모랫길: 물이 빠질 때만 드러나는 길이 부서진 배와 등대섬을 잇는다
OUT,SC,SMP=sys.argv[1],float(sys.argv[2]),int(sys.argv[3])
P=[(-26,-24),(-15,-16),(-7,-11.5),(-1,-5),(-3.5,2),(1,7),(7,9.5)]; B0=(12.5,14.5)
RAMP=[((6.4,9.2),(8.2,5.6),.2,1.2),((8.2,5.6),(16.6,4.4),1.2,5.0),((16.6,4.4),(14.6,9.6),5.0,8.2)]
def hf(X,Y):
    n=fbm(X/8,Y/8,4,1)-.5; r=rid(X/7,Y/7,4,2); d=pathd(X,Y,P)+n*3.0; h=-2.6+2.9*ss(8.5,1.5,d)+n*.5
    a=np.hypot((X-B0[0])/11.5,(Y-B0[1])/11)+n*.35; h=np.maximum(h,-2.6+10.6*ss(1.05,.42,a)+3.2*r*ss(1.0,.6,a)*ss(.35,.6,a)); b=np.hypot((X+22)/12,(Y-13)/9)+n*.4; h=np.maximum(h,-2.6+9*ss(1.0,.45,b)+2.5*r*ss(1,.5,b)); c=np.hypot((X-25)/9,(Y+17)/7)+n*.4; h=np.maximum(h,-2.6+5.5*ss(1.0,.4,c))
    q=np.clip(((X-B0[0])*5.2+(Y-B0[1])*2.4)/(5.2**2+2.4**2),0,1); t=1-ss(4.0,6.2,np.hypot(X-B0[0]-5.2*q,Y-B0[1]-2.4*q)); h=strata(h*(1-t)+8.2*t+2.2*(r-.5)*ss(.5,2,h)*(1-t),X,Y,2.0,.9)
    for (p,q,z0,z1) in RAMP:                                     # 바위 앞면을 깎아 낸 오르막
        u=np.clip(((X-p[0])*(q[0]-p[0])+(Y-p[1])*(q[1]-p[1]))/((q[0]-p[0])**2+(q[1]-p[1])**2),0,1); dd=np.hypot(X-p[0]-u*(q[0]-p[0]),Y-p[1]-u*(q[1]-p[1])); k=1-ss(1.35,2.1,dd); h=h*(1-k)+(z0+(z1-z0)*u)*k
    return h
G=Ground(-36,36,-36,44,hf); X,Y=G.X,G.Y; Z=G.z; nn=fbm(X/2,Y/2,3,8)-.5; d=pathd(X,Y,P)
sand=ss(1.6,.5,G.H)*ss(.9,.4,G.S); rip=np.sin((X*.5+Y*1.0+2.0*fbm(X/5,Y/5,3,5))*3.2)*.5+.5; wet=ss(.45,-.1,G.H)
G.paint((92,96,74),(112,108,84),(98,96,94),slope=(.5,1.1),extra=((sand,(172,152,118)),(sand*rip*.25,(140,120,92)),(wet*.75,(92,84,70)),(sand*(1-ss(.7,1.7,d+nn*1.6))*.5,(132,114,88)))); G.H=(G.H+sand*(rip-.5)*.05).astype(np.float32); G.build()
water(-.42,-70,70,-60,70,(28,56,62),rough=.09,amp=.07)
fm=mat('foam',(196,206,204),vary=.3,edge=0,rough=.9); from scipy import ndimage as ndi
# 등대: 섬 꼭대기에 서서 모랫길을 비춘다
lx,ly=B0; lz=8.0
L=Mesh(); L.prism(lx,ly,lz-1.5,3.0,2.7,2.6,14); L.prism(lx,ly,lz+1.0,2.35,1.6,7.4,14); L.prism(lx,ly,lz+8.3,1.6,2.2,.5,14); L.make('lh',STONE(),.05); T=Mesh(); [T.prism(lx,ly,lz+2.9+i*2.9,2.20-.29*i,2.02-.29*i,1.3,14) for i in range(2)]; T.make('bands',DSTONE(),.02)
I_=Mesh(); [I_.prism(lx+math.cos(a)*1.15,ly+math.sin(a)*1.15,lz+8.8,.08,.08,1.9,5) for a in np.linspace(0,6.28,9)[:-1]]; I_.prism(lx,ly,lz+10.7,1.7,.1,1.6,14); [I_.prism(lx+math.cos(a)*2.0,ly+math.sin(a)*2.0,lz+8.8,.05,.05,.9,5) for a in np.linspace(0,6.28,15)[:-1]]; I_.make('lan',IRON(),0); W=Mesh(); W.prism(lx,ly,lz+9.0,.7,.7,1.4,12); W.make('lamp',mat('lamp',(255,196,110),emi=6,edge=0,vary=0),0); torch(lx,ly,lz+9.5,900,(1,.72,.4),flame=.01); roundfoot('lighthouse',lx,ly,3.0); W=Mesh(); W.box(lx-.3,ly-2.75,lz+1,1.3,.3,2.4); W.make('door',WOOD(),.02)
house(17.9,17.0,Z(17.9,17.0),4.4,3.8,4.2,-.35,SLATE())
# 바위를 깎은 계단
for (p,q,z0,z1) in RAMP[1:]: a=math.atan2(q[1]-p[1],q[0]-p[0]); stairs(p[0]+.5*math.cos(a),p[1]+.5*math.sin(a),z0+.12,z1+.12,2.2,math.hypot(q[0]-p[0],q[1]-p[1])-.7,a,DSTONE(),side=False,ruin=True)
# 부서진 배: 모랫길에 얹혀 갈비뼈가 드러났다
def wreck(cx,cy,z,a,Lh=15,heel=-.42):
    c,s=math.cos(a),math.sin(a); ch,sh=math.cos(heel),math.sin(heel)
    def W(u,v,zz): v2=v*ch-zz*sh; z2=v*sh+zz*ch; return (cx+u*c-v2*s,cy+u*s+v2*c,z+z2)      # 배가 옆으로 누웠다
    half=lambda u:2.9*(1-abs(u/(Lh/2))**2.8)+.12; top=lambda u:2.9+1.5*(u/(Lh/2))**2; prof=lambda u,e,t:(e*half(u)*math.sin(min(1,t)*1.5)**.75,top(u)*t**1.5)
    B=Mesh(); K=Mesh(); n=20
    for i in range(n):
        u=-Lh/2+Lh*(i+.5)/n
        for e in(-1,1):
            stop=R.uniform(.82,1.05) if e>0 else (R.uniform(.45,1.0) if 5<i<14 else R.uniform(.85,1.05))
            for k in range(7):
                t0,t1=k/7,(k+1)/7
                if t1>stop: break
                V=[W(u+d,*prof(u,e,t)) for t in(t0,t1) for d in(-.11,.11)]; B.add([V[0],V[1],V[3],V[2]],[(0,1,2,3)])
    for e in(-1,1):
        for r_ in range(9):
            t=.12+r_*.10
            for i in range(24):
                u0,u1=-Lh/2+Lh*i/24,-Lh/2+Lh*(i+1)/24
                if (e<0 and 7<i<17 and r_>2+abs(i-12)*.7) or (e>0 and r_>7 and R.random()<.5) or R.random()<.05: continue
                K.add([W(u0,*prof(u0,e,t)),W(u1,*prof(u1,e,t)),W(u1,*prof(u1,e,t+.085)),W(u0,*prof(u0,e,t+.085))],[(0,1,2,3)])
    D_=Mesh()
    for i in range(15):
        if R.random()<.2: continue
        u=-6.6+i*.42; D_.add([W(u,-half(u)*.93,2.05),W(u+.34,-half(u)*.93,2.05),W(u+.34,half(u)*.93,2.05),W(u,half(u)*.93,2.05)],[(0,1,2,3)])
    for M_,n_,w_ in((B,'ribs',.20),(K,'planks',.09),(D_,'deck',.08)): o=M_.make(n_,WOOD(),0); s_=o.modifiers.new('s','SOLIDIFY'); s_.thickness=w_
    m_=Mesh(); p=Vector(W(-1.2,0,.4)); q=Vector(W(-1.2,0,9.0)); d=(q-p)
    for k in range(6): a0=p+d*k/6; a1=p+d*(k+1)/6; r=.24-.02*k; m_.add([(a0.x+math.cos(t)*r,a0.y+math.sin(t)*r,a0.z) for t in np.linspace(0,6.283,8)[:-1]]+[(a1.x+math.cos(t)*r*.92,a1.y+math.sin(t)*r*.92,a1.z) for t in np.linspace(0,6.283,8)[:-1]],[(v,(v+1)%7,7+(v+1)%7,7+v) for v in range(7)])
    m_.make('mast',WOOD(),0); rectfoot('wreck',cx,cy-.3,Lh*.94,5.0,a)
wreck(-13.6,-6.2,Z(-13.4,-7.6)*.0-.5,.52)
o=obj('sail',[(-14.6+i*.9-.25*j,-9.6+i*.5-j*.75,Z(-14,-10)+.12+.10*math.sin(i*2+j)) for j in range(5) for i in range(6)],[(j*6+i,j*6+i+1,j*6+i+7,j*6+i+6) for j in range(4) for i in range(5)],CLOTH((168,156,132)),True)
for x,y in((-6.4,-14.4),(-5.0,-13.6),(-19.4,-16.4),(-3.4,-9.4)): (crate if R.random()<.5 else barrel)(x,y,Z(x,y)-.12)
# 길을 알려 주는 말뚝 등불
for x,y in((-11.4,-16.0),(-3.4,-6.0),(-5.8,1.6),(1.9,5.0)):
    z=Z(x,y); B=Mesh(); B.prism(x,y,z-.5,.10,.07,3.0,6); B.box(x+.3,y,z+2.35,.7,.08,.08); B.make('lp',WOOD(),0); torch(x+.55,y,z+1.75,70,flame=.22); roundfoot('lamp-post',x,y,.18)
boat(3.6,-10.2,-.45,5,.5); boat(6.6,2.2,-.4,5.4,2.2)
for i in range(120):
    x=R.uniform(-32,33); y=R.uniform(-27,30); z=Z(x,y); q=float(pathd(np.array([x]),np.array([y]),P)[0])
    if q<4.6 or z>6.4 or not clear(x,y,1.8) or math.hypot(x-10,y-10)<4.6 or float(pathd(np.array([x]),np.array([y]),[RAMP[0][0],RAMP[1][0],RAMP[2][0],RAMP[2][1]])[0])<3.4: continue
    if z<-.2 and R.random()<.62: continue
    if z>2 and R.random()<.4: tree(x,y,z,R.uniform(5,7.5),R.choice(('pine','dead')))
    else: rock(x,y,z if z>-1.8 else -1.6,R.uniform(.7,2.2),mat('srock',(92,94,94),bump='rock',vary=.3))
hero(-8.3,-12.2,Z(-8.3,-12.2),3); hero(-2.7,-1.6,Z(-2.7,-1.6),4)
light(3.1,sky=(.46,.58,.74),skye=1.0,elev=43,suncol=(1,.86,.70)); shoot(OUT,-1,5.4,6.2,2200,1400,38,SMP,SC,.55)
