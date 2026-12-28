# Block-out kit: simple painted-clay shapes for composition pictures at the real game angle (orthographic, 0.5 rad above the ground).
# x right, y away from the viewer, z up, metres. Every solid thing registers its footprint so walking ground can be cut from the very same shapes.
import bpy,math,sys,numpy as np,random
from mathutils import Vector,Matrix,noise
import os; sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../world'))
from wcore import fbm as _fbm,ridged as _rid
PITCH=.5; SP,CP=math.sin(PITCH),math.cos(PITCH); R=random.Random(7); SOLID=[]; HERO=[]; WALK=[]; GR=[]
def fbm(x,y,o=4,s=0): return _fbm(np.asarray(x,float)+500,np.asarray(y,float)+500,o,s)
def rid(x,y,o=3,s=0): return _rid(np.asarray(x,float)+500,np.asarray(y,float)+500,o,s)
def ss(a,b,x): t=np.clip((np.asarray(x,float)-a)/(b-a),0,1); return t*t*(3-2*t)
def lin(c): return tuple((v/255)**2.2 for v in c)
bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene
M={}
def mat(name,col,rough=.85,bump=None,vary=.18,scale=1.0,vc=False,emi=0,metal=0,edge=.35,spec=.3):
    """painted clay: base colour, broad stains, fine grain, worn light edges and dark joints. bump: stone / brick / wood / tile / rock / None"""
    if name in M: return M[name]
    m=bpy.data.materials.new(name); M[name]=m; m.use_nodes=True; N,L=m.node_tree.nodes,m.node_tree.links; b=N['Principled BSDF']; b.inputs['Roughness'].default_value=rough; b.inputs['Metallic'].default_value=metal; b.inputs['Specular IOR Level'].default_value=spec
    tc=N.new('ShaderNodeTexCoord'); mp=N.new('ShaderNodeMapping'); L.new(tc.outputs['Object'],mp.inputs[0]); mp.inputs['Scale'].default_value=(scale,)*3
    if vc: base=N.new('ShaderNodeVertexColor'); base.layer_name='c'; src=base.outputs[0]
    else: base=N.new('ShaderNodeRGB'); base.outputs[0].default_value=(*lin(col),1); src=base.outputs[0]
    def noise_(sc_,d=4): n=N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=sc_; n.inputs['Detail'].default_value=d; L.new(tc.outputs['Object'],n.inputs[0]); return n.outputs[0]
    def mul(c,f,lo,hi):
        r=N.new('ShaderNodeMapRange'); L.new(f,r.inputs[0]); r.inputs[1].default_value=.3; r.inputs[2].default_value=.7; r.inputs[3].default_value=lo; r.inputs[4].default_value=hi
        x=N.new('ShaderNodeMix'); x.data_type='RGBA'; x.blend_type='MULTIPLY'; x.inputs[0].default_value=1; L.new(c,x.inputs[6]); g=N.new('ShaderNodeCombineColor'); [L.new(r.outputs[0],g.inputs[i]) for i in range(3)]; L.new(g.outputs[0],x.inputs[7]); return x.outputs[2]
    src=mul(src,noise_(.35),1-vary,1+vary*.6); src=mul(src,noise_(3.2,6),1-vary*.8,1+vary*.5); h=None
    if bump in('stone','brick','rock','tile'):
        v=N.new('ShaderNodeTexVoronoi'); v.feature='DISTANCE_TO_EDGE' if bump!='rock' else 'F1'; v.inputs['Scale'].default_value={'stone':1.8,'brick':2.1,'rock':.8,'tile':3.2}[bump]
        w=N.new('ShaderNodeVectorMath'); w.operation='MULTIPLY'; w.inputs[1].default_value={'brick':(.62,.62,1.35),'tile':(1,.8,1.6)}.get(bump,(1,1,1)); L.new(mp.outputs[0],w.inputs[0]); L.new(w.outputs[0],v.inputs[0])
        c=N.new('ShaderNodeMapRange'); L.new(v.outputs[0],c.inputs[0]); c.inputs[1].default_value=0; c.inputs[2].default_value=.07 if bump!='rock' else .8; h=c.outputs[0]
        if bump!='rock':
            v2=N.new('ShaderNodeTexVoronoi'); v2.inputs['Scale'].default_value=v.inputs['Scale'].default_value; L.new(w.outputs[0],v2.inputs[0]); s2=N.new('ShaderNodeSeparateColor'); L.new(v2.outputs['Color'],s2.inputs[0]); src=mul(src,s2.outputs[0],.80,1.12)
            r=N.new('ShaderNodeMapRange'); L.new(h,r.inputs[0]); r.inputs[3].default_value=.42; r.inputs[4].default_value=1; x=N.new('ShaderNodeMix'); x.data_type='RGBA'; x.blend_type='MULTIPLY'; x.inputs[0].default_value=1; L.new(src,x.inputs[6]); L.new(r.outputs[0],x.inputs[7]); src=x.outputs[2]
    if bump=='wood':
        w=N.new('ShaderNodeTexWave'); w.inputs['Scale'].default_value=1.6; w.inputs['Distortion'].default_value=4; L.new(mp.outputs[0],w.inputs[0]); h=w.outputs[1]; src=mul(src,h,.72,1.1)
    if edge:
        g=N.new('ShaderNodeNewGeometry'); r=N.new('ShaderNodeMapRange'); L.new(g.outputs['Pointiness'],r.inputs[0]); r.inputs[1].default_value=.44; r.inputs[2].default_value=.56; r.inputs[3].default_value=1-edge; r.inputs[4].default_value=1+edge*.7
        x=N.new('ShaderNodeMix'); x.data_type='RGBA'; x.blend_type='MULTIPLY'; x.inputs[0].default_value=1; x.clamp_result=False; L.new(src,x.inputs[6]); L.new(r.outputs[0],x.inputs[7]); src=x.outputs[2]
    L.new(src,b.inputs['Base Color'])
    b1=N.new('ShaderNodeBump'); b1.inputs['Strength'].default_value=.35; b1.inputs['Distance'].default_value=.05; L.new(noise_(7,7),b1.inputs['Height'])
    if h: b2=N.new('ShaderNodeBump'); b2.inputs['Strength'].default_value=.75; b2.inputs['Distance'].default_value=.09; L.new(h,b2.inputs['Height']); L.new(b2.outputs[0],b1.inputs['Normal'])
    L.new(b1.outputs[0],b.inputs['Normal'])
    if emi: b.inputs['Emission Color'].default_value=(*lin(col),1); b.inputs['Emission Strength'].default_value=emi
    return m
STONE=lambda:mat('stone',(132,126,116),bump='brick'); DSTONE=lambda:mat('dstone',(92,90,90),bump='brick'); BLACK=lambda:mat('black',(58,54,60),bump='brick',rough=.6); ROCK=lambda:mat('rock',(112,106,98),bump='rock',vary=.3); WOOD=lambda:mat('wood',(98,72,50),bump='wood',scale=1.3); PLASTER=lambda:mat('plaster',(186,172,146),vary=.25)
SLATE=lambda:mat('slate',(78,80,86),bump='tile'); RED=lambda:mat('redroof',(108,62,50),bump='tile'); IRON=lambda:mat('iron',(60,58,56),rough=.5,metal=.6); CLOTH=lambda c=(130,34,30):mat('cloth%s'%(c,),c,vary=.25); THATCH=lambda:mat('thatch',(150,124,76),bump='wood',scale=2.4)
def obj(name,v,f,m,smooth=False,bevel=0):
    me=bpy.data.meshes.new(name); me.from_pydata([tuple(p) for p in v],[],[tuple(q) for q in f]); me.update(); o=bpy.data.objects.new(name,me); sc.collection.objects.link(o); me.materials.append(m)
    if smooth: me.polygons.foreach_set('use_smooth',[True]*len(me.polygons))
    if bevel: b=o.modifiers.new('b','BEVEL'); b.width=bevel; b.segments=2; b.limit_method='ANGLE'
    return o
class Mesh:
    """collects boxes and prisms into one object"""
    def __init__(s): s.v=[]; s.f=[]
    def add(s,v,f): n=len(s.v); s.v+=v; s.f+=[[i+n for i in q] for q in f]
    def box(s,x,y,z,w,d,h,rot=0,jit=0,taper=1):
        c,q=math.cos(rot),math.sin(rot); V=[]
        for k in(0,1):
            t=1 if k==0 else taper
            for a,b in((-1,-1),(1,-1),(1,1),(-1,1)):
                px,py=a*w/2*t+R.uniform(-jit,jit),b*d/2*t+R.uniform(-jit,jit); V.append((x+px*c-py*q,y+px*q+py*c,z+h*k+R.uniform(-jit,jit)*k))
        s.add(V,[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])
    def prism(s,x,y,z,r0,r1,h,n=8,rot=0,jit=0):
        a=[rot+2*math.pi*i/n for i in range(n)]; V=[(x+math.cos(t)*r0,y+math.sin(t)*r0,z) for t in a]+[(x+math.cos(t)*(r1+R.uniform(-jit,jit)),y+math.sin(t)*(r1+R.uniform(-jit,jit)),z+h+R.uniform(-jit,jit)*2) for t in a]
        s.add(V,[tuple(range(n-1,-1,-1)),tuple(range(n,2*n))]+[(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)])
    def make(s,name,m,bevel=.05,smooth=False): return obj(name,s.v,s.f,m,smooth,bevel) if s.v else None
def foot(kind,pts,lean=False): SOLID.append((kind,[tuple(p) for p in pts],lean))
def clear(x,y,r,pad=.25):
    """is this round spot free of every footprint placed so far"""
    from shapely.geometry import Polygon,Point
    p=Point(x,y).buffer(r+pad); return not any(p.intersects(Polygon(s[1])) for s in SOLID)
def rectfoot(kind,x,y,w,d,rot=0,lean=False):
    c,q=math.cos(rot),math.sin(rot); foot(kind,[(x+a*w/2*c-b*d/2*q,y+a*w/2*q+b*d/2*c) for a,b in((-1,-1),(1,-1),(1,1),(-1,1))],lean)
def roundfoot(kind,x,y,r,lean=False): foot(kind,[(x+math.cos(t)*r,y+math.sin(t)*r) for t in np.linspace(0,2*math.pi,13)[:-1]],lean)
def strata(h,X,Y,step=2.4,amt=.8,s=0):
    """breaks a smooth rise into ledges of rock, so a cliff is not a stretched cloth"""
    w=h+(fbm(X/5,Y/5,4,60+s)-.5)*step*1.5+(fbm(X/1.6,Y/1.6,3,61+s)-.5)*step*.35; q=w/step; f=np.floor(q); r=(f+ss(.35,.9,q-f))*step; gy,gx=np.gradient(h,abs(Y[1,0]-Y[0,0])); k=ss(.7,1.5,np.hypot(gx,gy)); return h+(r-w+(w-h)*.6)*amt*k
# ---- the ground: one height field; colour is painted by slope, height and the paths given
class Ground:
    def __init__(s,x0,x1,y0,y1,hf,step=.22):
        s.x0,s.y0,s.step=x0,y0,step; nx,ny=int((x1-x0)/step)+1,int((y1-y0)/step)+1; s.X,s.Y=np.meshgrid(x0+np.arange(nx)*step,y0+np.arange(ny)*step); s.H=hf(s.X,s.Y).astype(np.float32); s.C=None
        gy,gx=np.gradient(s.H,step); s.S=np.hypot(gx,gy); GR.append(s)
    def at(s,x,y):
        i=np.clip((np.asarray(x)-s.x0)/s.step,0,s.X.shape[1]-1.01); j=np.clip((np.asarray(y)-s.y0)/s.step,0,s.X.shape[0]-1.01); a,b=i.astype(int),j.astype(int); u,v=i-a,j-b; H=s.H; return (H[b,a]*(1-u)+H[b,a+1]*u)*(1-v)+(H[b+1,a]*(1-u)+H[b+1,a+1]*u)*v
    def z(s,x,y): return float(s.at(x,y))
    def paint(s,low=(96,100,62),high=(116,112,74),rock=(112,106,98),slope=(.55,1.1),extra=()):
        n=fbm(s.X/7,s.Y/7,4,3)[...,None]; m=fbm(s.X/1.3,s.Y/1.3,3,4)[...,None]; k=ss(.35,.65,n); c=np.array(low)*(1-k)+np.array(high)*k
        for mask,col in extra: a=np.clip(mask,0,1)[...,None]; c=c*(1-a)+np.array(col)*a
        r=ss(slope[0],slope[1],s.S+(m[...,0]-.5)*.5)[...,None]; c=c*(1-r)+np.array(rock)*(.75+.5*m)*r; s.C=c*(.82+.36*m)
    def build(s,m=None,name='ground'):
        ny,nx=s.X.shape; v=np.c_[s.X.ravel(),s.Y.ravel(),s.H.ravel()].astype(np.float32); I=np.arange(nx*ny).reshape(ny,nx); f=np.stack([I[:-1,:-1],I[:-1,1:],I[1:,1:],I[1:,:-1]],-1).reshape(-1,4)
        me=bpy.data.meshes.new(name); me.vertices.add(len(v)); me.vertices.foreach_set('co',v.ravel()); me.loops.add(f.size); me.loops.foreach_set('vertex_index',f.ravel().astype(np.int32)); me.polygons.add(len(f)); me.polygons.foreach_set('loop_start',np.arange(0,f.size,4,dtype=np.int32)); me.polygons.foreach_set('use_smooth',np.ones(len(f),bool)); me.update()
        a=me.color_attributes.new('c','FLOAT_COLOR','POINT'); q=np.ones((len(v),4),np.float32); q[:,:3]=(np.clip(s.C.reshape(-1,3),0,255)/255)**2.2; a.data.foreach_set('color',q.ravel()); me.materials.append(m or mat('ground',(0,0,0),vc=True,edge=.25,vary=.16,rough=.95)); o=bpy.data.objects.new(name,me); sc.collection.objects.link(o); return o
def pathd(X,Y,P):
    """distance to a polyline"""
    d=np.full(X.shape,1e9)
    for (ax,ay),(bx,by) in zip(P,P[1:]):
        t=np.clip(((X-ax)*(bx-ax)+(Y-ay)*(by-ay))/((bx-ax)**2+(by-ay)**2+1e-9),0,1); d=np.minimum(d,np.hypot(X-ax-t*(bx-ax),Y-ay-t*(by-ay)))
    return d
# ---- things
def rock(x,y,z,r,m=None,seed=None,flat=.75,kind='rock',solid=True,sink=.25):
    seed=R.randint(0,9999) if seed is None else seed; bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=4 if r>1.2 else 3,radius=1); o=bpy.context.object; off=Vector((seed*1.7,seed*.3,0))
    for v in o.data.vertices:
        p=v.co.normalized(); a=noise.fractal(p*1.1+off,1,2,4); c=noise.cell(p*1.7+off); v.co=p*(1+.34*a+.16*(c-.5)); v.co.z=v.co.z*flat
        v.co.z=min(v.co.z,.62*flat+.12*a)
    o.scale=(r*R.uniform(.85,1.2),r*R.uniform(.8,1.1),r); o.rotation_euler=(0,0,R.uniform(0,6.28)); o.location=(x,y,z+r*flat*(.5-sink)); o.data.materials.append(m or ROCK()); s=o.modifiers.new('d','DISPLACE'); t=bpy.data.textures.get('rk') or bpy.data.textures.new('rk','VORONOI'); t.noise_scale=.55; s.texture=t; s.strength=-.12*1; s.mid_level=.4
    if solid and r>.55: roundfoot(kind,x,y,r*.86)
    return o
_tree={}
def tree(x,y,z,h=9,kind='pine',solid=True,col=None):
    key=(kind,R.randint(0,2),col)
    if key not in _tree:
        t=Mesh(); L=Mesh(); H=1.0
        if kind=='pine':
            t.prism(0,0,0,.035,.012,.95,7)
            for i in range(11):
                q=i/10; r=.235*(1-q)**.85+.02; zz=.14+q*.80
                for j in range(9):
                    a=j*.698+i*.4+R.uniform(-.2,.2); rr=r*R.uniform(.75,1.15); L.add([(0,0,zz+.085),(math.cos(a-.30)*rr*.8,math.sin(a-.30)*rr*.8,zz-.02),(math.cos(a)*rr,math.sin(a)*rr,zz-.055),(math.cos(a+.30)*rr*.8,math.sin(a+.30)*rr*.8,zz-.02)],[(0,1,2),(0,2,3)])
            lc=col or (52,64,48)
        elif kind=='dead':
            def br(p,d,l,r,n):
                q=p+d*l; a=d.orthogonal().normalized(); b=d.cross(a); i=len(t.v); t.v+=[tuple(p+(a*math.cos(k*1.571)+b*math.sin(k*1.571))*r) for k in range(4)]+[tuple(q+(a*math.cos(k*1.571)+b*math.sin(k*1.571))*r*.62) for k in range(4)]; t.f+=[[i+k,i+(k+1)%4,i+4+(k+1)%4,i+4+k] for k in range(4)]
                if n:
                    for k in range(R.choice((2,2,3))): e=(d+Vector((R.uniform(-1,1),R.uniform(-1,1),R.uniform(-.25,.7)))*.75).normalized(); br(q,e,l*R.uniform(.55,.8),r*.6,n-1)
            br(Vector((0,0,0)),Vector((.05,.03,1)).normalized(),.34,.04,5); lc=None
        else:
            t.prism(0,0,0,.05,.03,.5,8)
            for i in range(170):
                a,b=R.uniform(0,6.28),R.uniform(-.35,1); rr=.30*math.sqrt(max(.05,1-b*b*.8))*R.uniform(.7,1.05); c=Vector((math.cos(a)*rr,math.sin(a)*rr,.66+b*.27)); n=Vector((R.uniform(-1,1),R.uniform(-1,1),R.uniform(0,1))).normalized(); u=n.orthogonal().normalized()*.085; w=n.cross(u); L.add([tuple(c-u-w),tuple(c+u-w*.4),tuple(c+u*.6+w),tuple(c-u*.8+w*.7)],[(0,1,2,3)])
            for i in range(5): a=i*1.25; c=(math.cos(a)*.13,math.sin(a)*.13,.62+.05*(i%2)); L.prism(*c,.13,.05,.22,7,a)
            lc=col or (74,82,48)
        a=t.make('t',mat('bark',(74,60,48),bump='wood'),0); b=L.make('l',mat('leaf%s'%(lc,),lc,vary=.45,edge=0),0) if lc else None
        for o in(a,b):
            if o: o.location=(0,0,-500)
        _tree[key]=(a,b)
    rot=R.uniform(0,6.28); s=h*R.uniform(.88,1.12); tilt=None
    for src in _tree[key]:
        if src: o=bpy.data.objects.new('tree',src.data); sc.collection.objects.link(o); o.location=(x,y,z-.1); e_=(R.uniform(-.04,.04),R.uniform(-.04,.04),rot); tilt=tilt or e_; o.rotation_euler=tilt; o.scale=(s,s,s)
    if solid: roundfoot('tree',x,y,max(.35,h*.045))
def crenel(M_,x0,y0,x1,y1,z,t,h=1.0,step=1.7,w=.95):
    L=math.hypot(x1-x0,y1-y0); n=int(L/step); a=math.atan2(y1-y0,x1-x0); nx,ny=-math.sin(a),math.cos(a)
    for i in range(n):
        for e in(-1,1): q=(i+.5)/n; M_.box(x0+(x1-x0)*q+nx*(t/2-.22)*e,y0+(y1-y0)*q+ny*(t/2-.22)*e,z,w,.44,h*R.uniform(.92,1.05),a,.02)
def wall(x0,y0,x1,y1,z,h,t=2.0,m=None,broken=None,cren=True,name='wall',base=3):
    """a wall run; broken: function of 0..1 that says how much of the height still stands"""
    m=m or STONE(); L=math.hypot(x1-x0,y1-y0); a=math.atan2(y1-y0,x1-x0); B=Mesh(); n=max(1,int(L/1.6)); 
    for i in range(n):
        q=(i+.5)/n; x,y=x0+(x1-x0)*q,y0+(y1-y0)*q; hh=h if not broken else h*max(0,broken(q)); 
        if hh<.25: continue
        B.box(x,y,z-base,L/n+.02,t,base+hh,a,.0 if not broken or broken(q)>.97 else .10); 
        if cren and(not broken or broken(q)>.97) and i%1==0:
            for e in(-1,1): B.box(x-math.sin(a)*(t/2-.2)*e,y+math.cos(a)*(t/2-.2)*e,z+hh,L/n*.58,.42,.95,a,.02)
        if broken is None or broken(q)>.35: pass
    B.make(name,m,.05)
    if broken is None: rectfoot(name,(x0+x1)/2,(y0+y1)/2,L,t,a)
    else:
        run=[(i+.5)/n for i in range(n) if h*max(0,broken((i+.5)/n))>=.25]
        for q in run: rectfoot(name,x0+(x1-x0)*q,y0+(y1-y0)*q,L/n+.03,t,a,True)
def tower(x,y,z,r,h,m=None,n=12,roof=None,ruin=0,base=3,rh=None,name='tower',win=True):
    m=m or STONE(); B=Mesh(); B.prism(x,y,z-base,r*1.12,r,base+1.6,n); B.prism(x,y,z+1.5,r,r*.95,h-1.5,n)
    if ruin:
        for i in range(n*2):
            a=i*math.pi/n; hh=ruin*R.uniform(.1,1)*(.5+.5*math.sin(a+1)); B.box(x+math.cos(a)*r*.82,y+math.sin(a)*r*.82,z+h,r*.42,r*.34,hh+.1,a+1.57,.08)
    else:
        B.prism(x,y,z+h-.1,r*1.0,r*1.16,.7,n); B.prism(x,y,z+h+.55,r*1.16,r*1.16,.5,n)
        for i in range(n): a=(i+.5)*2*math.pi/n; B.box(x+math.cos(a)*r*1.02,y+math.sin(a)*r*1.02,z+h+1.0,r*.30,r*.24,.95,a+1.57,.02)
    B.make(name,m,.06)
    if win:
        W=Mesh()
        for q in(.45,.75):
            for a in(-1.57,-.6,-2.5): W.box(x+math.cos(a)*r*.965,y+math.sin(a)*r*.965,z+h*q,.34,.3,1.3,a+1.57)
        W.make('slit',mat('hole',(14,12,12),edge=0,vary=0),0)
    if roof: C=Mesh(); C.prism(x,y,z+h+1.0,r*1.22,.05,rh or r*2.3,n); C.make('roof',roof,.03)
    roundfoot(name,x,y,r*1.12)
def arch(x,y,z,w,h,t,H,W,a=0,m=None,ped=3.0,name='gate',foot_=True):
    """a block of masonry W wide and H high with a pointed gateway w x h through it (thickness t)"""
    m=m or STONE(); B=Mesh(); c,s=math.cos(a),math.sin(a); P=lambda u:(x+u*c,y+u*s)
    for e in(-1,1): u=e*(w/2+(W-w)/4); B.box(*P(u),z-ped,(W-w)/2,t,ped+H,a)
    n=9; hs=h*.55
    for i in range(n):
        u0=-w/2+w*i/n; u1=u0+w/n; mid=(u0+u1)/2; top=hs+(h-hs)*max(0,1-(abs(mid)/(w/2))**1.7); B.box(*P(mid),z+top,w/n+.01,t,H-top,a)
    for e in(-1,1):
        for i in range(7): q=i/6; u=e*(w/2+.05)*(1-q); zz=hs+(h-hs)*(1-(abs(u)/(w/2+.05))**1.7) if i else hs*.5; B.box(*P(u),z+zz-.1,.5,t+.5,.5,a)
    B.make(name,m,.05)
    if foot_:
        for e in(-1,1): rectfoot(name,*P(e*(w/2+(W-w)/4)),(W-w)/2,t,a)
def stairs(x,y,z0,z1,w,run,a=math.pi/2,m=None,side=True,ruin=False):
    """steps that climb in direction a (default: up the screen)"""
    m=m or STONE(); n=max(2,int((z1-z0)/.30)); B=Mesh(); c,s=math.cos(a),math.sin(a); WALK.append((x,y,z0,z1,w,run,a))
    for i in range(n):
        q=(i+.5)/n*run; ww=w*(1 if not ruin else R.uniform(.86,1)); B.box(x+c*q,y+s*q,z0-2,run/n+.03,ww,(i+1)*(z1-z0)/n+2,a,.0 if not ruin else .05)
    if side:
        for e in(-1,1):
            for i in range(6): q=(i+.5)/6*run; B.box(x+c*q-s*e*(w/2+.35),y+s*q+c*e*(w/2+.35),z0-2,run/6+.02,.7,2.6+(i+.6)*(z1-z0)/6,a)
            rectfoot('stair-side',x+c*run/2-s*e*(w/2+.35),y+s*run/2+c*e*(w/2+.35),run,.7,a,True)
    B.make('stairs',m,.03)
def house(x,y,z,w,d,h,a=0,roof=None,rh=None,up=True,chim=True,base=3):
    B=Mesh(); B.box(x,y,z-base,w,d,base+h*.5,a); B.make('hstone',STONE(),.05); T=Mesh(); T.box(x,y,z+h*.5,w*1.06,d*1.06,h*.5,a); T.make('hplaster',PLASTER(),.03); W=Mesh(); c,s=math.cos(a),math.sin(a); P=lambda u,v:(x+u*c-v*s,y+u*s+v*c)
    for u in np.linspace(-.5,.5,5): W.box(*P(u*w*1.06,-d*.535),z+h*.5,.24,.16,h*.5,a)
    for v in np.linspace(-.5,.5,4):
        for e in(-1,1): W.box(*P(e*w*.535,v*d*1.06),z+h*.5,.16,.24,h*.5,a)
    for zz in(h*.5,h*.97): W.box(*P(0,-d*.54),z+zz,w*1.08,.2,.26,a); [W.box(*P(e*w*.54,0),z+zz,.2,d*1.08,.26,a) for e in(-1,1)]
    W.box(*P(-w*.18,-d*.51),z,1.15,.2,2.1,a); W.make('beams',WOOD(),.02); G=Mesh()
    for u in(.05,.3): G.box(*P(u*w,-d*.545),z+h*.62,.8,.1,.85,a)
    G.make('win',mat('win',(255,176,84),emi=1.1,edge=0),0)
    rh=rh or d*.62; o=.55; V=[]; F=[]
    for u in(-1,1):
        for v,zz in((-1,0),(0,1),(1,0)): V.append((*P(u*(w/2*1.06+o),v*(d/2*1.06+o)),z+h+(rh if zz else -.35)))
    V2=[(p[0],p[1],p[2]+.22) for p in V]; F=[(0,3,4,1),(1,4,5,2)]; k=6; obj('roof',V+V2,[(0,1,4,3),(1,2,5,4),(6,9,10,7),(7,10,11,8),(0,3,9,6),(5,2,8,11),(0,6,7,1),(1,7,8,2),(3,4,10,9),(4,5,11,10)],roof or SLATE(),0,.04); obj('gable',[V[0],V[1],V[2],V[3],V[4],V[5]],[(0,1,2),(3,5,4)],PLASTER())
    if chim: C=Mesh(); C.box(*P(w*.3,d*.12),z+h,.9,.9,rh*1.05,a); C.make('chim',DSTONE(),.05)
    rectfoot('house',x,y,w*1.06,d*1.06,a)
def torch(x,y,z,e=60,col=(1,.5,.16),flame=.34,r=.12):
    l=bpy.data.objects.new('t',bpy.data.lights.new('t','POINT')); sc.collection.objects.link(l); l.location=(x,y-.25,z+.5); l.data.energy=e; l.data.color=col; l.data.shadow_soft_size=r
    B=Mesh(); B.prism(x,y,z,flame*.5,flame*.05,flame*2.6,7,0,.02); B.make('flame',mat('flame',(255,112,28),emi=3.2,edge=0,vary=0),0)
def brazier(x,y,z,e=160,m=None):
    B=Mesh(); B.prism(x,y,z,.5,.3,.9,8); B.prism(x,y,z+.85,.35,.8,.55,10); B.make('braz',m or IRON(),.03); torch(x,y,z+1.35,e,flame=.6); roundfoot('brazier',x,y,.6)
def banner(x,y,z,h=5,w=1.3,c=(130,34,30)):
    B=Mesh(); B.prism(x,y,z,.09,.06,h,6); B.box(x+w*.45,y,z+h-.3,w*1.1,.09,.09); B.make('pole',WOOD(),0); n=8; V=[(x+.12+w*.85*i/3,y+.12*math.sin(j*.9+i),z+h-.35-(h*.55)*j/n-(.35*(i%2) if j==n else 0)) for j in range(n+1) for i in range(4)]; obj('flag',V,[(j*4+i,j*4+i+1,j*4+i+5,j*4+i+4) for j in range(n) for i in range(3)],CLOTH(c),True); roundfoot('pole',x,y,.15)
def crate(x,y,z,s=.9): B=Mesh(); a=R.uniform(0,1.5); B.box(x,y,z,s,s,s,a); B.box(x,y,z+s*.42,s*1.05,s*1.05,s*.14,a); B.make('crate',WOOD(),.03); rectfoot('crate',x,y,s,s,a)
def barrel(x,y,z,r=.42): B=Mesh(); B.prism(x,y,z,r*.85,r,.5,12); B.prism(x,y,z+.5,r,r*.85,.5,12); B.make('barrel',WOOD(),.02); roundfoot('barrel',x,y,r)
def boat(x,y,z,L=6,a=0,mast=0):
    n=9; V=[]; F=[]
    for i in range(n):
        q=i/(n-1)*2-1; w=L*.17*(1-abs(q)**2.4)+.03; zz=.55+.5*q*q
        for u,h in((-1,zz),(-.62,.05),(.62,.05),(1,zz)): V.append((q*L/2,u*w,h))
    F=[(i*4+k,i*4+k+1,i*4+k+5,i*4+k+4) for i in range(n-1) for k in range(3)]; o=obj('boat',V,F,WOOD()); s=o.modifiers.new('s','SOLIDIFY'); s.thickness=.12; o.location=(x,y,z-.15); o.rotation_euler=(0,0,a)
    if mast: B=Mesh(); B.prism(x,y,z,.12,.07,mast,7); B.box(x,y,z+mast*.75,L*.42,.1,.1,a+1.57); B.make('mast',WOOD(),0)
def grave(x,y,z,s=1): B=Mesh(); a=R.uniform(-.2,.2); B.box(x,y,z-.3,.8*s,.24,1.3*s,a,.04,.9); B.make('grave',STONE(),.06); rectfoot('grave',x,y,.8*s,.3,a)
def rubble(G,x,y,r,n,m=None,size=(.18,.7),flat=True):
    for i in range(n):
        a=R.uniform(0,6.28); d=r*math.sqrt(R.random()); s=R.uniform(*size)*(1-.5*d/r); px,py=x+math.cos(a)*d,y+math.sin(a)*d; B=Mesh(); B.box(px,py,G.z(px,py)-.12*s,s*R.uniform(.8,1.6),s,s*R.uniform(.5,.9),R.uniform(0,3),.12*s); B.make('rub',m or STONE(),.03)
def water(z,x0,x1,y0,y1,col=(34,58,62),rough=.10,amp=.05,name='water'):
    m=bpy.data.materials.new(name); m.use_nodes=True; N,L=m.node_tree.nodes,m.node_tree.links; b=N['Principled BSDF']; b.inputs['Base Color'].default_value=(*lin(col),1); b.inputs['Roughness'].default_value=rough; b.inputs['Specular IOR Level'].default_value=.6; tc=N.new('ShaderNodeTexCoord'); mp=N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(1,.55,1); L.new(tc.outputs['Object'],mp.inputs[0]); n=N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=1.1; n.inputs['Detail'].default_value=5; n.inputs['Distortion'].default_value=1.2; L.new(mp.outputs[0],n.inputs[0]); u=N.new('ShaderNodeBump'); u.inputs['Strength'].default_value=.5; u.inputs['Distance'].default_value=amp*4; L.new(n.outputs[0],u.inputs['Height']); L.new(u.outputs[0],b.inputs['Normal'])
    return obj(name,[(x0,y0,z),(x1,y0,z),(x1,y1,z),(x0,y1,z)],[(0,1,2,3)],m)
def pool(G,z,cond=None,col=(34,58,62),rough=.10,amp=.05,name='pool'):
    """water only where the ground lies below it, so its edge is always the shore"""
    from scipy import ndimage as ndi
    m=(G.H<z+.05)&(np.ones_like(G.H,bool) if cond is None else cond); m=ndi.binary_dilation(m,iterations=2)&(G.H<z+1.2); w=water(z,0,1,0,1,col,rough,amp,name); mt=w.data.materials[0]; bpy.data.objects.remove(w); c=m[:-1,:-1]&m[1:,1:]&m[:-1,1:]&m[1:,:-1]; j,i=np.where(c); nx=G.X.shape[1]; I=lambda a,b:a*nx+b; F=np.stack([I(j,i),I(j,i+1),I(j+1,i+1),I(j+1,i)],-1); u,inv=np.unique(F,return_inverse=True); V=np.c_[G.X.ravel()[u],G.Y.ravel()[u],np.full(len(u),z)]; return obj(name,V.tolist(),inv.reshape(-1,4).tolist(),mt)
def lavamat():
    if 'lava' in M: return M['lava']
    m=bpy.data.materials.new('lava'); M['lava']=m; m.use_nodes=True; N,L=m.node_tree.nodes,m.node_tree.links; b=N['Principled BSDF']; tc=N.new('ShaderNodeTexCoord'); v=N.new('ShaderNodeTexVoronoi'); v.feature='DISTANCE_TO_EDGE'; v.inputs['Scale'].default_value=.42; n=N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=.7; n.inputs['Detail'].default_value=6; x=N.new('ShaderNodeVectorMath'); x.operation='ADD'; L.new(tc.outputs['Object'],n.inputs[0]); L.new(tc.outputs['Object'],x.inputs[0]); L.new(n.outputs['Color'],x.inputs[1]); L.new(x.outputs[0],v.inputs[0])
    r=N.new('ShaderNodeValToRGB'); e=r.color_ramp.elements; e[0].position=0; e[0].color=(1,.40,.012,1); e[1].position=.17; e[1].color=(.010,.004,.003,1); q=r.color_ramp.elements.new(.055); q.color=(.8,.13,.0,1); L.new(v.outputs[0],r.inputs[0]); L.new(r.outputs[0],b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value=.62; b.inputs['Base Color'].default_value=(.012,.010,.010,1); b.inputs['Roughness'].default_value=.6; return m
def light(sun=3.6,sky=(.46,.56,.74),skye=.75,elev=48,suncol=(1,.86,.68),soft=2.5):
    wd=bpy.data.worlds.new('w'); sc.world=wd; wd.use_nodes=True; b=wd.node_tree.nodes['Background']; b.inputs[0].default_value=(*sky,1); b.inputs[1].default_value=skye
    e=math.radians(elev); s=bpy.data.objects.new('s',bpy.data.lights.new('s','SUN')); sc.collection.objects.link(s); s.rotation_euler=Vector((-math.cos(e),-.18*math.cos(e),math.sin(e))).to_track_quat('Z','Y').to_euler(); s.data.energy=sun; s.data.angle=math.radians(soft); s.data.color=suncol
def scr(x,y,z,S): return ((x-S['cx'])*S['ppm']+S['w']/2,S['h']/2-((y-S['cy'])*SP+(z-S['cz'])*CP)*S['ppm'])
def hero(x,y,z,row=4,f=0): HERO.append((x,y,z,row,f))
def audit(path,cell=.25,deck=()):
    """Is what you see what stops you? The scene is probed with rays at body height and compared with the footprints, cell by cell."""
    from shapely.geometry import Polygon,box
    from shapely import contains_xy
    from scipy import ndimage as ndi
    G=GR[0]; x0,y0=G.x0+1,G.y0+1; nx,ny=int((G.X.shape[1]*G.step-2)/cell),int((G.X.shape[0]*G.step-2)/cell); X,Y=np.meshgrid(x0+(np.arange(nx)+.5)*cell,y0+(np.arange(ny)+.5)*cell); H=G.at(X,Y); base=H.copy(); ramp=np.zeros(X.shape,bool)
    for x,y,z0,z1,w,run,a in WALK:
        c,s=math.cos(a),math.sin(a); u=(X-x)*c+(Y-y)*s; v=-(X-x)*s+(Y-y)*c; m=(u>=-.3)&(u<=run+.35)&(np.abs(v)<w/2); base=np.where(m,np.maximum(base,z0+(z1-z0)*np.clip(u/run,0,1)),base); ramp|=m
    for x,y,L,w,a,z in deck: c,s=math.cos(a),math.sin(a); u=(X-x)*c+(Y-y)*s; v=-(X-x)*s+(Y-y)*c; m=(u>=0)&(u<=L)&(np.abs(v)<w/2); base=np.where(m,z,base); ramp|=m
    foot=np.zeros(X.shape,bool); core=np.zeros(X.shape,bool); grow=np.zeros(X.shape,bool)
    for k,p,l in SOLID:
        g=Polygon(p).buffer(0); b=g.bounds; i0,i1=int((b[0]-x0)/cell)-2,int((b[2]-x0)/cell)+3; j0,j1=int((b[1]-y0)/cell)-2,int((b[3]-y0)/cell)+3; s_=(slice(max(0,j0),max(0,j1)),slice(max(0,i0),max(0,i1)))
        if X[s_].size==0: continue
        foot[s_]|=contains_xy(g.buffer(.05),X[s_],Y[s_]); core[s_]|=contains_xy(g.buffer(-cell),X[s_],Y[s_]); grow[s_]|=contains_xy(g.buffer(cell),X[s_],Y[s_])
    gy,gx=np.gradient(ndi.gaussian_filter(base,.8),cell); steep=(np.hypot(gx,gy)>1.0)&~ramp; wet=(H<-.35)&~ramp
    dg=bpy.context.evaluated_depsgraph_get(); bpy.context.view_layer.update(); seen=np.zeros(X.shape,bool); d=Vector((0,0,-1)); flat=~steep&~wet
    for j,i in zip(*np.where(flat)):
        ok,loc,_,_,o,_=sc.ray_cast(dg,Vector((X[j,i],Y[j,i],base[j,i]+1.5)),d,distance=1.05)
        if ok and not o.name.startswith(('ground','rub','water','pool')): seen[j,i]=True
    SK=('ground','rub','water','pool'); 
    def hit(x,y,b,top=1.6,low=.45):
        ok,loc,_,_,o,_=sc.ray_cast(dg,Vector((x,y,b+top)),d,distance=top-low)
        if ok: return not o.name.startswith(SK)
        ok,loc,_,_,o,_=sc.ray_cast(dg,Vector((x,y,b+1.0)),Vector((0,0,1)),distance=60)      # started inside something solid: the first face above it is seen from behind
        if ok and not o.name.startswith(SK): n=_; return bool(sc.ray_cast(dg,Vector((x,y,b+1.0)),Vector((0,0,1)),distance=60)[2].z>.3)
        return False
    seen=np.zeros(X.shape,bool)
    for j,i in zip(*np.where(flat)):
        seen[j,i]=sum(hit(X[j,i]+a*cell,Y[j,i]+e*cell,base[j,i]) for a in(-.4,-.13,.13,.4) for e in(-.4,-.13,.13,.4))>=1
    for k_,p_,l_ in SOLID:
        a_=np.array(p_); cxy=a_.mean(0)
        if np.ptp(a_,0).max()<cell*2: seen[int((cxy[1]-y0)/cell),int((cxy[0]-x0)/cell)]=True        # a pole thinner than a cell
    r=int(math.ceil(.3/cell)); yy,xx=np.mgrid[-r:r+1,-r:r+1]; disk=xx*xx+yy*yy<=(.3/cell)**2+.01; hx,hy=HERO[0][:2]; at_=lambda x,y:(int((y-y0)/cell),int((x-x0)/cell)); g1=lambda m:ndi.binary_dilation(m,np.ones((3,3)))
    def walkable(stop):
        lab,n=ndi.label(~ndi.binary_dilation(stop,disk)); me=lab[at_(hx,hy)]; free=(lab==me)&(me>0); return free
    rng=np.random.default_rng(5); PT=np.c_[rng.uniform(X[0,0],X[0,-1],160000),rng.uniform(Y[0,0],Y[-1,0],160000)]; jj=((PT[:,1]-y0)/cell).astype(int); ii=((PT[:,0]-x0)/cell).astype(int); k=flat[jj,ii]; jj,ii,PT=jj[k],ii[k],PT[k]
    hb=np.array([hit(x,y,base[a,b]) for (x,y),a,b in zip(PT,jj,ii)]); cnt=np.zeros(X.shape); np.add.at(cnt,(jj,ii),1); got=np.zeros(X.shape); np.add.at(got,(jj,ii),hb*1.0); near=g1(got>0)
    def judge(name,solid):
        """independent of how the cells were made: random points, other heights. A miss counts only if it is more than one cell out"""
        gs=g1(solid); through=(got>0)&~gs; ghost=solid&flat&~near&(ndi.uniform_filter(cnt,3)*9>=4)
        for j,i in zip(*np.where(ghost)):      # look much harder before calling a wall invisible
            if any(hit(X[j,i]+a,Y[j,i]+b,base[j,i]) for a,b in rng.uniform(-1.5*cell,1.5*cell,(400,2))): ghost[j,i]=False
        stop=solid|steep|wet; free=walkable(stop); body=ndi.binary_dilation(stop,disk); lab,n=ndi.label(~body&~free); s=np.bincount(lab.ravel())[1:]
        res=dict(walk_through=int(through.sum()),invisible=int(ghost.sum()),reach_m2=int(free.sum()*cell*cell),cut_off=int((s>=8).sum()),heroes=[bool(free[at_(*h[:2])]) for h in HERO]); print('AUDIT',name,res,[(round(float(X[j,i]),1),round(float(Y[j,i]),1)) for j,i in list(zip(*np.where(through)))[:4]],[(round(float(X[j,i]),1),round(float(Y[j,i]),1)) for j,i in list(zip(*np.where(ghost)))[:4]]); return stop,free,through,ghost
    A1=judge('footprints written by hand',foot)
    A2=judge('taken from the shapes',seen)
    shut=~ndi.binary_dilation(A2[1],disk)&~(seen|steep|wet); thin=ndi.binary_dilation(A2[1],disk); s3=seen|(flat&~thin); lab,n=ndi.label(~ndi.binary_dilation(s3|steep|wet,disk)); print('AUDIT separate pieces of open ground after closing',n,'closed cells',int(shut.sum())); A3=(s3|steep|wet,walkable(s3|steep|wet)); cam=Vector((0,-CP,SP)); sight=np.zeros(X.shape,bool)
    for j in range(X.shape[0]):
        for i in range(X.shape[1]): sight[j,i]=not sc.ray_cast(dg,Vector((X[j,i],Y[j,i],base[j,i]+.35)),cam,distance=90)[0]
    np.savez(path,sight=sight,X=X,Y=Y,base=base,cell=cell,hand=np.array(A1),auto=np.array(A2),closed=np.array(A3),seen=seen,steep=steep,wet=wet)
def shoot(path,cx,cy,cz,w,h,ppm=27.3,smp=32,scale=1.0,exposure=0,look='AgX - Medium High Contrast',depth=True):
    """w x h points at ppm points a metre; scale<1 draws a small proof of the same frame"""
    import os
    if os.environ.get("AUDIT"): audit(path[:-4]+".npz",deck=globals().get("DECK",())); import json; json.dump(dict(cx=cx,cy=cy,cz=cz,w=w,h=h,ppm=ppm,solid=SOLID,hero=HERO),open(path[:-4]+".json","w")); return
    cam=bpy.data.objects.new('c',bpy.data.cameras.new('c')); sc.collection.objects.link(cam); sc.camera=cam; cam.data.type='ORTHO'; cam.data.ortho_scale=max(w,h)/ppm; cam.rotation_euler=(math.pi/2-PITCH,0,0); cam.location=Vector((cx,cy,cz))+Vector((0,-CP,SP))*250; cam.data.clip_end=700
    r=sc.render; r.engine='CYCLES'; r.resolution_x=int(w*scale); r.resolution_y=int(h*scale); c=sc.cycles; c.samples=smp; c.use_denoising=True; c.max_bounces=4; c.device='CPU'; c.use_adaptive_sampling=True; c.adaptive_threshold=.05; sc.view_settings.view_transform='AgX'; sc.view_settings.look=look; sc.view_settings.exposure=exposure; r.filepath=path; r.image_settings.file_format='PNG'
    bpy.ops.render.render(write_still=True)
    import json; json.dump(dict(cx=cx,cy=cy,cz=cz,w=w,h=h,ppm=ppm,solid=SOLID,hero=HERO),open(path[:-4]+'.json','w'))
