# relief picture of a world plan, straight from above.  python relief.py <name> [px wide] [samples]
import bpy,sys,math,numpy as np,time
from mathutils import Vector
from scipy import ndimage as ndi
nm=sys.argv[1]; PX=int(sys.argv[2]) if len(sys.argv)>2 else 1000; SMP=int(sys.argv[3]) if len(sys.argv)>3 else 24
d=np.load(nm+'.npz'); H=d['H']; W,D=float(d['W']),float(d['D']); water=d['water']; wl=d['wl']; K=2; VE=1.8; S=.01
import os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); from engine import fbm,ridged
nz,nx=H.shape; h=ndi.zoom(np.minimum(H,1000),K,order=1); X,Z=np.meshgrid((np.arange(nx*K)+.5)*4/K,(np.arange(nz*K)+.5)*4/K)
gz,gx=np.gradient(ndi.gaussian_filter(H,1.2),4); sl=ndi.zoom(np.hypot(gx,gz),K,order=1); h=h+(ridged(X/26,Z/26,3,7)-.5)*np.clip(sl-.25,0,1)*16
bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene
def grid(name,h,mat):
    r,c=h.shape; v=np.empty((r*c,3),np.float32); v[:,0]=((np.arange(c)+.5)/c*W-W/2).repeat(r).reshape(c,r).T.ravel()*S; v[:,1]=-(((np.arange(r)+.5)/r*D-D/2).repeat(c))*S; v[:,2]=h.ravel()*VE*S
    I=np.arange(r*c).reshape(r,c); f=np.stack([I[1:,:-1],I[1:,1:],I[:-1,1:],I[:-1,:-1]],-1).reshape(-1,4); me=bpy.data.meshes.new(name); me.vertices.add(len(v)); me.vertices.foreach_set('co',v.ravel()); me.loops.add(f.size); me.loops.foreach_set('vertex_index',f.ravel().astype(np.int32)); me.polygons.add(len(f)); me.polygons.foreach_set('loop_start',np.arange(0,f.size,4,dtype=np.int32)); me.polygons.foreach_set('use_smooth',np.ones(len(f),bool)); me.update()
    o=bpy.data.objects.new(name,me); sc.collection.objects.link(o); me.materials.append(mat); return o
def attr(me,name,a): q=np.ones((a.shape[0]*a.shape[1],4),np.float32); q[:,:3]=a.reshape(-1,3); at=me.color_attributes.new(name,'FLOAT_COLOR','POINT'); at.data.foreach_set('color',q.ravel())
def mat(name,rough=.9,col=None,vc=None,emi=None,alpha=None,spec=.2):
    m=bpy.data.materials.new(name); m.use_nodes=True; N,L=m.node_tree.nodes,m.node_tree.links; b=N['Principled BSDF']; b.inputs['Roughness'].default_value=rough; b.inputs['Specular IOR Level'].default_value=spec
    if col: b.inputs['Base Color'].default_value=(*col,1)
    if vc: a=N.new('ShaderNodeVertexColor'); a.layer_name=vc; L.new(a.outputs[0],b.inputs['Base Color'])
    if emi: b.inputs['Emission Color'].default_value=(*emi[:3],1); b.inputs['Emission Strength'].default_value=emi[3]
    if alpha: b.inputs['Alpha'].default_value=alpha
    return m
lin=lambda c:(np.asarray(c,float)/255)**2.2
col=np.stack([ndi.zoom(d['col'][...,k].astype(np.float32),K,order=1) for k in range(3)],-1); col*=(.93+.14*fbm(X/9,Z/9,2,8))[...,None]
g=grid('land',h,mat('land',vc='c')); attr(g.data,'c',lin(np.clip(col,0,255)))
# water: surface at its own level, deeper is darker
w1=(water==1)|(water==2); lv=np.where(water==2,H+1.2,wl); i=ndi.distance_transform_edt(~w1,return_indices=True)[1]; lvf=ndi.gaussian_filter(lv[tuple(i)],1.0); near=ndi.maximum_filter(w1.astype(np.uint8),3)>0
ws=np.where(near,lvf,H-30); dep=np.clip(ws-H,0,14)/14; dep=ndi.gaussian_filter(dep,1); sea=ndi.distance_transform_edt(~d['land'])*4; dk=np.clip(np.maximum(dep,np.clip(sea/260,0,1)),0,1)[...,None]
cw=np.array([74,112,114])*(1-dk)+np.array([20,48,66])*dk; cw=np.where((water==2)[...,None],np.array([58,72,58]),cw)
k=grid('water',ws,mat('water',.12,vc='c',spec=.5)); attr(k.data,'c',lin(cw))
if (water==3).any():
    n=ndi.maximum_filter((water==3).astype(np.uint8),2)>0; ls=np.where(n,H+4,H-40); grid('lava',ls,mat('lava',.5,(.5,.06,.01),emi=(1,.09,.004,.75)))
# trees as instanced clumps, larger than life so they read
rng=np.random.default_rng(4); GR={0:((62,68,44),1.0),1:((38,50,40),1.0),2:((92,80,68),.6)}
for q in range(3):
    p=np.clip(d['TD'][q],0,1); j,i2=np.where(rng.random(p.shape)<p*.62); x=(i2+rng.random(len(i2)))*4; z=(j+rng.random(len(j)))*4; hh=H[j,i2]
    for v in range(3):
        s=slice(v,None,3); pts=np.c_[(x[s]-W/2)*S,-(z[s]-D/2)*S,hh[s]*VE*S]
        if len(pts)<1: continue
        me=bpy.data.meshes.new('p'); me.from_pydata(pts.tolist(),[],[]); po=bpy.data.objects.new('p',me); sc.collection.objects.link(po); po.instance_type='VERTS'
        r=(4.6,5.8,7.2)[v]*S*GR[q][1]
        if q==0: bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2,radius=r,location=(0,0,r*.7))
        else: bpy.ops.mesh.primitive_cone_add(vertices=7,radius1=r*.85,depth=r*(3 if q==1 else 2.4),location=(0,0,r*1.3))
        t=bpy.context.object; c=lin(GR[q][0])*(.75,1,1.25)[v]; t.data.materials.append(mat('t',.95,tuple(c))); t.data.polygons.foreach_set('use_smooth',[True]*len(t.data.polygons)); bpy.ops.object.transform_apply(location=True); t.parent=po
wd=bpy.data.worlds.new('w'); sc.world=wd; wd.use_nodes=True; b=wd.node_tree.nodes['Background']; b.inputs[0].default_value=(.62,.70,.85,1); b.inputs[1].default_value=.75
s=bpy.data.objects.new('s',bpy.data.lights.new('s','SUN')); sc.collection.objects.link(s); s.rotation_euler=Vector((-1,.85,1.05)).to_track_quat('Z','Y').to_euler(); s.data.energy=3.6; s.data.angle=math.radians(3); s.data.color=(1,.92,.8)
cam=bpy.data.objects.new('c',bpy.data.cameras.new('c')); sc.collection.objects.link(cam); sc.camera=cam; cam.data.type='ORTHO'; cam.data.ortho_scale=max(W,D)*S; cam.location=(0,0,60); cam.data.clip_end=200
r=sc.render; r.engine='CYCLES'; r.resolution_x=PX; r.resolution_y=int(PX*D/W); c=sc.cycles; c.samples=SMP; c.use_denoising=True; c.max_bounces=3; c.device='CPU'; sc.view_settings.view_transform='AgX'; sc.view_settings.look='AgX - Medium High Contrast'; sc.view_settings.exposure=.25; r.filepath=nm+'_relief.png'; t0=time.time(); bpy.ops.render.render(write_still=True); print('render',round(time.time()-t0))
