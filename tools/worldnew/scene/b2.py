from kit import *
# 2안 · 용의 화구: 무너진 화구 턱에서 용암이 넘쳐 떨어지고, 그 위를 검은 다리가 건넌다
OUT,SC,SMP=sys.argv[1],float(sys.argv[2]),int(sys.argv[3])
lx=lambda Y:2.5+2.6*np.sin(Y/9+.4); TOP=9.5; edge=lambda X:9.5+2.4*np.sin(X/7+1)-2.6*np.exp(-((X-4)/4.5)**2)
def hf(X,Y):
    n=fbm(X/8,Y/8,4,1)-.5; r=rid(X/8,Y/8,4,2); c=ss(-1.6,2.0,Y-edge(X)+(r-.5)*2.6); h=(1.0+n*1.8)*(1-c)+(TOP+n*1.6)*c; d=np.abs(X-lx(Y)); w=3.8+1.2*np.sin(Y/5); ch=1-ss(w,w+2.4,d+n*2.4); h=h-ch*(1-c)*4.0-ch*c*2.8
    s=np.maximum(ss(17,29,X+.2*Y),ss(17,29,-X+.25*Y)); return strata(h+s*(7+10*r)*ss(-26,-4,Y),X,Y,2.0,.9)
G=Ground(-36,36,-36,50,hf); X,Y=G.X,G.Y; road=[(-16,-26),(-14,-14),(-10,-5.5),(-4,-3.6)]; r2=[(9,-3.0),(12,1),(12.5,5.6)]; rd=np.minimum(pathd(X,Y,road),pathd(X,Y,r2)); k=(1-ss(2.6,5.5,rd))*(np.abs(X-lx(Y))>4.6); G.H=(G.H*(1-k)+1.4*k).astype(np.float32); gy,gx=np.gradient(G.H,G.step); G.S=np.hypot(gx,gy); Z=G.z
nn=fbm(X/2,Y/2,3,8)-.5; rm=1-ss(1.5,3.6,rd+nn*2.6); heat=np.exp(-np.clip(np.abs(X-lx(Y))-3.8,0,9)/2.2)
G.paint((56,51,50),(70,63,61),(54,49,52),slope=(.5,1.1),extra=((ss(.55,.72,fbm(X/6,Y/6,4,9))*.8,(92,86,82)),(rm*.8,(96,84,76)),(heat*.55,(44,30,26)))); G.build(mat('ground',(0,0,0),vc=True,edge=.4,vary=.22,rough=.85))
a=pool(G,-1.35,Y<11); a.data.materials.clear(); a.data.materials.append(lavamat()); b=pool(G,TOP-1.4,(Y>edge(X)-.9)&(np.abs(X-lx(Y))<4.6),name='upper-lava'); b.data.materials.clear(); b.data.materials.append(lavamat())
def fall(x,w,top,bot,y0,out):
    V=[];F=[];nx,nz=22,20
    for j in range(nz+1):
        t=j/nz
        for i in range(nx+1): u=i/nx*2-1; V.append((x+u*w*(1+.1*t)+.2*math.sin(u*8+t*3),y0-out*t**.6-.3*abs(u)-.25*math.sin(u*7),top-(top-bot)*t))
    m=bpy.data.materials.new('lf'); m.use_nodes=True; N,L=m.node_tree.nodes,m.node_tree.links; q=N['Principled BSDF']; tc=N.new('ShaderNodeTexCoord'); mp=N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(1.6,1,.13); n=N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=1.5; n.inputs['Detail'].default_value=7; r=N.new('ShaderNodeValToRGB'); e=r.color_ramp.elements; e[0].position=.40; e[0].color=(.02,.006,.004,1); e[1].position=.66; e[1].color=(1,.40,.012,1); z=e.new(.52); z.color=(.72,.11,0,1); L.new(tc.outputs['Object'],mp.inputs[0]); L.new(mp.outputs[0],n.inputs[0]); L.new(n.outputs[0],r.inputs[0]); L.new(r.outputs[0],q.inputs['Emission Color']); q.inputs['Emission Strength'].default_value=.62; q.inputs['Base Color'].default_value=(.01,.01,.01,1)
    obj('fall',V,[(j*(nx+1)+i,j*(nx+1)+i+1,(j+1)*(nx+1)+i+1,(j+1)*(nx+1)+i) for j in range(nz) for i in range(nx)],m,True)
xe=float(lx(np.array(8.0))); fall(xe,4.2,TOP-1.38,-1.4,float(edge(np.array(xe)))-.8,2.2)
# 다리: 검은 돌, 가운데 난간이 부서졌다
B=Mesh(); x0,x1=-5.0,10.0; n=26
for i in range(n):
    q=(i+.5)/n; x=x0+(x1-x0)*q; z=1.4+1.5*math.sin(q*math.pi); B.box(x,-3.3+.35*q,z-.9,(x1-x0)/n+.02,4.6,.95); 
    for e in(-1,1):
        if not(e<0 and .42<q<.62): B.box(x,-3.3+.35*q+e*2.05,z,(x1-x0)/n*.72,.5,.95+.12*(i%2),0,.03)
for q in(.18,.82): x=x0+(x1-x0)*q; B.box(x,-3.2,-5,1.8,4.8,6.6)
B.make('bridge',BLACK(),.05)
import kit; w_=(x1-x0)/n; kit.DECK=[(x0+w_*i-.02,-3.3+.35*(i+.5)/n,w_+.04,4.6,0,1.45+1.5*math.sin((i+.5)/n*math.pi)) for i in range(n)]      # 검사할 때 다리 위를 걷는 땅으로 본다
for e in(-1,1): rectfoot('rail',(x0+x1)/2,-3.12+e*2.05,x1-x0,.5,.023,True)
def pillar(x,y,z,h,r=.85,broken=0,lit=0):
    B=Mesh(); B.box(x,y,z-1,r*2.8,r*2.8,1.5); B.prism(x,y,z+.5,r,r*.86,h,10,0,.0 if not broken else .25); 
    if not broken: B.box(x,y,z+.5+h,r*2.5,r*2.5,.7)
    B.make('pillar',BLACK(),.06); rectfoot('pillar',x,y,r*2.8,r*2.8)
    if lit: brazier_top(x,y,z+h+1.2)
def brazier_top(x,y,z): B=Mesh(); B.prism(x,y,z,.3,.8,.5,10); B.make('bt',IRON(),.02); torch(x,y,z+.45,220,flame=.6)
pillar(-6.8,-.4,Z(-6.8,-.4),5.6,lit=1); pillar(-6.4,-7.0,Z(-6.4,-7.0),5.6,lit=1); pillar(11.4,-7.4,Z(11.4,-7.4),2.6,broken=1); pillar(14.8,-1.6,Z(14.8,-1.6),5.0,lit=1)
stairs(12.6,5.2,1.4,TOP,4.6,6.0,math.radians(96),BLACK(),ruin=True)
arch(12.2,14.6,TOP,3.6,5.4,3,8.6,9.5,.05,BLACK()); tower(5.6+13.4,15.4,TOP,2.6,10,BLACK(),ruin=3)
wall(-22,14.5,-7,13.2,TOP,5.5,2,BLACK(),broken=lambda q:.9-.55*q+.25*math.sin(q*10)); 
# 옛 용의 갈비뼈
bone=mat('bone',(176,162,138),vary=.3)
sp=lambda t:(-12.6+3.4*t+.8*math.sin(t*3),-20.5+12.5*t)
for i in range(8):
    B=Mesh(); t=.16+i*.095; cx,cy=sp(t); h=(3.9-.42*abs(i-3)); w=2.5-.16*abs(i-3)
    for e in(-1,1):
        P=[Vector((cx+e*(math.sin(a*2.45)*w*(.85+.15*math.sin(i*7))),cy+.5*a,Z(cx,cy)+.15+h*(1-math.cos(a*2.2))*.62)) for a in np.linspace(0,1 if (i,e)!=(5,1) else .45,12)]
        for k,(p,q) in enumerate(zip(P,P[1:])):
            r=.26*(1-.75*k/11); u=(q-p).normalized(); s1=u.orthogonal().normalized(); s2=u.cross(s1); V=[tuple(o_+(s1*math.cos(v)+s2*math.sin(v))*rr) for o_,rr in((p,r),(q,r*.93)) for v in np.linspace(0,2*math.pi,7)[:-1]]; B.add(V,[(v,(v+1)%6,6+(v+1)%6,6+v) for v in range(6)])
    B.make('rib',bone,0,True)
B=Mesh()
for i in range(26): t=i/25; cx,cy=sp(t); s_=.5+.45*math.sin(t*3.0); B.box(cx,cy,Z(cx,cy)-.2,s_*1.1,s_*.55,s_*.95,.2,.08)
B.make('spine',bone,.1); x,y=sp(1.12); S_=Mesh(); z=Z(x,y); S_.box(x,y,z-.1,2.0,2.4,1.5,.2,.2,.75); S_.box(x+.3,y+1.9,z-.1,1.2,1.9,.8,.2,.12,.7)
for e in(-1,1): [S_.prism(x+e*(.75+.3*k),y-.9-.55*k,z+1.0+.28*k,.26-.06*k,.2-.06*k,.55,6) for k in range(3)]
S_.make('skull',bone,.15); 
for t in(.1,.3,.5,.7,.95): roundfoot('bones',*sp(t),1.3,True)
for x,y,e in((-3,-9,900),(4,-10,1100),(1,-18,900),(3,3,1200),(6,17,700),(3,24,700)):
    l=bpy.data.objects.new('g',bpy.data.lights.new('g','AREA')); sc.collection.objects.link(l); zz=-1.0 if y<9 else TOP-1; l.location=(x,y,zz+.3); l.rotation_euler=(math.pi,0,0); l.data.energy=e; l.data.color=(1,.28,.06); l.data.size=6; l.visible_camera=False
for i in range(80):
    x=R.uniform(-31,31); y=R.uniform(-26,24); q=float(rd[int((y+36)/.22),int((x+36)/.22)])
    if q<4.4 or abs(x-float(lx(np.array(y))))<6.5 or abs(y-float(edge(np.array(x))))<3 or not clear(x,y,2.0): continue
    rock(x,y,Z(x,y),R.uniform(.6,2.4),mat('brock',(74,68,68),bump='rock',vary=.3)) if R.random()<.8 else tree(x,y,Z(x,y),R.uniform(4,7),'dead')
hero(-1.5,-3.2,2.3,2); hero(-14.2,-9.5,Z(-14.2,-9.5),2)
light(2.0,sky=(.42,.40,.52),skye=.8,elev=46,suncol=(1,.80,.66)); shoot(OUT,0,1.0,4.6,2200,1400,38,SMP,SC,.8)
