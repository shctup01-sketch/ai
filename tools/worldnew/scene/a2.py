from kit import *
# 1안 · 용의 발원지: 갈라진 산꼭대기 호수에서 떨어지는 폭포와, 그 곁을 오르는 무너진 큰 계단
OUT,SC,SMP=sys.argv[1],float(sys.argv[2]),int(sys.argv[3])
fx=lambda Y:3+2.2*np.sin(Y/7+.6)                       # 물길 가운데
TOP=17.0
def edge(X): return 13+3.2*np.sin(X/8+.4)+1.6*np.sin(X/3.1)-3.2*np.exp(-((X-3)/4.5)**2)      # 절벽 선
def hf(X,Y):
    n=fbm(X/8,Y/8,4,1)-.5; r=rid(X/7,Y/7,4,2); cl=ss(-1.8,2.4,Y-edge(X)+(r-.5)*3.2); h=(1.2+n*2)*(1-cl)+(TOP+n*2.2)*cl
    mid=ss(-1.4,1.4,Y-(edge(X)-9)+(r-.5)*2.4)*ss(-4,-9,X)*(1-cl); h=h+mid*7.6                       # 왼쪽 중간 턱
    d=np.abs(X-fx(Y)); w=3.6+2.4*ss(8,-4,Y)+5*ss(-2,-16,Y); ch=1-ss(w,w+3,d+n*2); low=(1-cl); h=h-ch*low*(3.0)-ch*cl*1.5
    pool=1-ss(6.2,8.6,np.hypot((X-3)*.9,(Y-7.0)*1.0)+n*2); h=h-pool*low*2.4*(1-ch); wall_=np.maximum(ss(19,28,X+.2*Y),ss(18,28,-X+.15*Y)); return h+wall_*(8+10*r)*ss(-24,-6,Y)
G=Ground(-36,36,-36,50,hf); X,Y=G.X,G.Y; Z=G.z; nn=fbm(X/2,Y/2,3,8)-.5
path=np.minimum(pathd(X,Y,[(-14,-24),(-12,-14),(-10,-8),(-10.5,-3)]),pathd(X,Y,[(-10.5,5),(-9,9),(-6.5,11)])); rm=1-ss(1.4,3.4,path+nn*2.5); wet=1-ss(6,13,np.hypot(X-3,(Y-5)*.8)+nn*4)
G.paint((70,68,66),(88,82,78),(84,78,82),slope=(.5,1.0),extra=((ss(.55,.7,fbm(X/6,Y/6,4,9))*.6,(74,80,62)),(rm*.85,(112,102,94)),(wet*.6,(48,48,54)))); G.build(mat('ground',(0,0,0),vc=True,edge=.35,vary=.2,rough=.8))
water(-1.1,-60,60,-60,10.5,(30,52,60),rough=.08,amp=.09)
# 위쪽 호수의 물과 떨어지는 물
W=water(TOP-1.15,-22,26,14.2,70,(34,58,70),rough=.06,amp=.05,name='lake')
m=bpy.data.materials.new('fall'); m.use_nodes=True; N,L=m.node_tree.nodes,m.node_tree.links; b=N['Principled BSDF']; tc=N.new('ShaderNodeTexCoord'); mp=N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(2.3,1,.10); L.new(tc.outputs['Object'],mp.inputs[0]); n=N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=1.5; n.inputs['Detail'].default_value=8; n.inputs['Distortion'].default_value=.6; L.new(mp.outputs[0],n.inputs[0]); r=N.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].position=.38; r.color_ramp.elements[0].color=(.05,.11,.14,1); r.color_ramp.elements[1].position=.66; r.color_ramp.elements[1].color=(.72,.82,.88,1); L.new(n.outputs[0],r.inputs[0]); L.new(r.outputs[0],b.inputs['Base Color']); b.inputs['Roughness'].default_value=.35; a=N.new('ShaderNodeMapRange'); L.new(n.outputs[0],a.inputs[0]); a.inputs[1].default_value=.34; a.inputs[2].default_value=.5; a.inputs[3].default_value=.35; a.inputs[4].default_value=1; L.new(a.outputs[0],b.inputs['Alpha'])
def fall(x,w,top,bot,y0,out):
    V=[];F=[];nx,nz=26,30
    for j in range(nz+1):
        t=j/nz; 
        for i in range(nx+1): u=i/nx*2-1; V.append((x+u*w*(1+.18*t)+.25*math.sin(u*9+t*2),y0-out*t**.55-.5*math.sin(u*5+1)-.4*abs(u),top-(top-bot)*t))
    F=[(j*(nx+1)+i,j*(nx+1)+i+1,(j+1)*(nx+1)+i+1,(j+1)*(nx+1)+i) for j in range(nz) for i in range(nx)]; obj('fall',V,F,m,True)
fall(3,4.0,TOP-.9,-1.0,11.6,3.0); fall(9.2,1.0,TOP-.6,-.9,11.8,2.4); fall(-2.6,.8,TOP-.5,-.9,12.6,2.6)
fm=bpy.data.materials.new('mist'); fm.use_nodes=True; q=fm.node_tree.nodes; q['Principled BSDF'].inputs['Base Color'].default_value=(.8,.88,.92,1); q['Principled BSDF'].inputs['Alpha'].default_value=.10; q['Principled BSDF'].inputs['Roughness'].default_value=1
for i in range(26): bpy.ops.mesh.primitive_uv_sphere_add(segments=20,ring_count=10,radius=R.uniform(.7,2.0),location=(3+R.uniform(-5,5),7.6+R.uniform(-2,1.2),-1+R.uniform(0,1.4))); o=bpy.context.object; o.scale=(1.5,1,.7); o.data.materials.append(fm); o.data.polygons.foreach_set('use_smooth',[True]*len(o.data.polygons)); o.visible_shadow=False
# 무너진 큰 계단: 아래 터에서 중간 턱으로, 턱에서 문으로
z0=Z(-10.5,-5); stairs(-10.4,-3.6,z0,8.9,6.4,7.4,math.radians(92),BLACK(),ruin=True); stairs(-7.6,9.2,8.9,TOP+.4,5.2,6.6,math.radians(74),BLACK(),ruin=True)
arch(-5.2,17.6,TOP+.2,4.2,6.6,3.4,11.0,11.0,-.12,BLACK()); tower(-12.2,18.8,TOP,2.9,14,BLACK(),ruin=3); tower(1.2,20.0,TOP-.3,2.4,9.5,BLACK(),ruin=3.2)
wall(-26,21,-15,19.4,TOP,7,2.2,BLACK(),broken=lambda q:.35+.65*q-.25*math.sin(q*9)); wall(9,21.5,24,22.5,TOP,7,2.2,BLACK(),broken=lambda q:.9-.8*q+.2*math.sin(q*11))
# 계단을 지키던 용머리 석상 둘: 하나는 떨어져 뒹군다
def dragon(x,y,z,s,a):
    B=Mesh(); B.box(x,y,z,2.6*s,2.6*s,2.2*s,a); B.box(x,y,z+2.2*s,2.1*s,2.1*s,.5*s,a); p=Vector((x,y,z+2.7*s)); d=Vector((math.cos(a),math.sin(a),0))
    for i in range(9): t=i/8; c=p+d*(math.sin(t*3.0)*.9*s-.3*s)+Vector((0,0,t*3.1*s)); B.prism(c.x,c.y,c.z,(.85-.45*t)*s,(.80-.45*t)*s,.5*s,9,0,.03)
    h=p+d*.5*s+Vector((0,0,3.2*s)); B.box(h.x,h.y,h.z,1.5*s,.8*s,.7*s,a,.06,.8); f=h+d*1.0*s; B.box(f.x,f.y,f.z-.05*s,1.1*s,.55*s,.42*s,a,.05,.8)
    for e in(-1,1): u=Vector((-d.y,d.x,0))*e; [B.prism(*(h-d*(.4+.35*i)*s+u*(.35+.12*i)*s+Vector((0,0,(.6+.35*i)*s))),(.17-.04*i)*s,(.12-.04*i)*s,.42*s,6) for i in range(3)]
    B.make('dragon',BLACK(),.07); rectfoot('statue',x,y,2.7*s,2.7*s,a)
dragon(-14.9,-5.4,Z(-14.9,-5.4)-.2,1.15,-.9); B=Mesh(); x,y=-5.6,-5.9; B.box(x,y,Z(x,y)-.2,3,3,2.3,.3,.1); B.make('ped',BLACK(),.07); rectfoot('statue',x,y,3,3,.3)
rubble(G,-4.4,-9.4,3.2,26,BLACK(),(.3,1.3)); rubble(G,-10,-6,4,20,BLACK()); rubble(G,-8,8,3,14,BLACK()); rubble(G,-4,14,3.4,18,BLACK(),(.3,1.1))
for x,y,e in((-14.2,-9.2,170),(-6.8,-12.4,170)): brazier(x,y,Z(x,y),e)
torch(-8.4,15.7,TOP+3.4,150); torch(-1.9,15.0,TOP+3.4,150)
for i in range(70):
    x=R.uniform(-30,30); y=R.uniform(-22,14); d=abs(x-float(fx(np.array(y))))
    if d<5.5+max(0,-y)*.25 or float(path[int((y+36)/.22),int((x+36)/.22)])<4.2 or (-15<x<-3 and -8<y<18) or math.hypot(x-3,y-7)<8.5: continue
    if y>edge(np.array(x))-3: continue
    rock(x,y,Z(x,y),R.uniform(.6,2.4)) if R.random()<.7 else tree(x,y,Z(x,y),R.uniform(5,8),'dead')
for i in range(12): a=R.uniform(3.3,6.1); rock(3+math.cos(a)*8.6,7+math.sin(a)*8.2,-1.3,R.uniform(.6,1.7))
hero(-11.6,-12.6,Z(-11.6,-12.6),4); hero(-9.4,-10.6,Z(-9.4,-10.6),3)
light(3.0,sky=(.40,.52,.74),skye=.85,elev=46,suncol=(1,.88,.74)); shoot(OUT,-1.5,1.5,7.5,2200,1400,43.7,SMP,SC,.55)
