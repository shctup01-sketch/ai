# 꺼진 큰 화톳불: 야영지의 모닥불 자리를 키우고 장작을 높이 세운다.  blender bonf.blend -b -P bake.py -- <나갈폴더> <샘플> [look]
import bpy,sys,math,json,time,random,numpy as np; from mathutils import Vector,Euler,Matrix
A=sys.argv[sys.argv.index('--')+1:]; OUT=A[0]; SPP=int(A[1]); LOOK=len(A)>2; T=time.time(); K=40.84; SE_=.47943; sc=bpy.context.scene
try:
    p=bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type='OPTIX'; p.get_devices(); [setattr(d,'use',d.type!='CPU') for d in p.devices]; sc.cycles.device='GPU'
except Exception as e: print('gpu',e)
O=bpy.data.objects; C=Vector((88,-1,0)); R=random.Random(5); S=1.42
for o in list(O):
    if o.type!='MESH': continue
    if o.name=='f' or max(o.dimensions)>50: O.remove(o); continue
    d=(o.location-C); d.z=0; pit=o.name.startswith(('stone_fire_pit','숯','namaqualand_boulders','namaqualand_rocks_01'))
    if o.name.startswith(('fern','nettle')) and d.length<.9*1.0: O.remove(o); continue
    if o.name.startswith(('dry_','bark_','grass','rock_moss','namaqualand_stones')) and d.length<.95: O.remove(o); continue
    o.location=(o.location-C)*S
    if pit: o.scale*=S; o.location.z-=.01
ash=bpy.data.materials['namaqualand_rocks_02'] if 'namaqualand_rocks_02' in bpy.data.materials else None
for o in O:
    if o.name.startswith('숯'): o.data=o.data.copy(); o.data.materials.clear(); o.data.materials.append(ash)
L0=sorted((o for o in O if o.name.startswith('곧은 장작')),key=lambda o:o.name); base=L0[0]; sx,sy,sz=base.scale; lx,ly,lz=[base.dimensions[i] for i in range(3)]; n=0
def log(r,az,L,thick,tilt,off=0,lean=0,z0=.06):      # 밑동이 가운데에서 r 떨어진 az 쪽, 위쪽은 가운데로 기운다
    global n; o=L0[n%len(L0)].copy(); sc.collection.objects.link(o); n+=1; f=L/lx; g=thick/ly; o.scale=(sx*f,sy*g,sz*g); d=az+math.pi+lean; roll=R.uniform(0,6.28)
    o.rotation_mode='QUATERNION'; q=Matrix.Rotation(d,4,'Z')@Matrix.Rotation(-tilt,4,'Y')@Matrix.Rotation(roll,4,'X'); o.rotation_quaternion=q.to_quaternion(); up=(q@Vector((1,0,0))); b=Vector((r*math.cos(az)-off*math.sin(az),r*math.sin(az)+off*math.cos(az),z0)); o.location=b+up*L/2; o.hide_render=False; o.name='앞 장작' if math.sin(az)<-.3 else '세운 장작'; return o
for i in range(7): log(.5,i*6.283/7+.3+R.uniform(-.2,.2),R.uniform(1.05,1.35),R.uniform(.17,.22),R.uniform(1.0,1.15),R.uniform(-.08,.08),R.uniform(-.1,.1))
for i in range(10): log(R.uniform(.68,.84),i*6.283/10+R.uniform(-.2,.2),R.uniform(1.6,2.25),R.uniform(.19,.27),R.uniform(1.04,1.16),R.uniform(-.12,.12),R.uniform(-.13,.13))
for az,r,L in((-1.95,.98,.95),(-1.05,1.0,.85),(.35,1.02,.9),(2.7,1.0,.9)): log(r,az,L,.16,.55,R.uniform(-.1,.1),R.uniform(-.4,.4),.1)
for o in L0: O.remove(o)
me=bpy.data.meshes.new('재'); N=28; vs_=[(0,0,.13)]+[(rr*math.cos(i*6.283/N),rr*math.sin(i*6.283/N),h+R.uniform(-.015,.015)) for rr,h in((.35,.125),(.68,.1),(.93,.0)) for i in range(N)]; fs_=[(0,1+i,1+(i+1)%N) for i in range(N)]+[(1+k*N+i,1+(k+1)*N+i,1+(k+1)*N+(i+1)%N,1+k*N+(i+1)%N) for k in(0,1) for i in range(N)]; me.from_pydata(vs_,[],fs_); m=bpy.data.materials.new('재'); m.use_nodes=True; nt=m.node_tree; b=next(x for x in nt.nodes if x.type=='BSDF_PRINCIPLED'); b.inputs['Roughness'].default_value=1; ns=nt.nodes.new('ShaderNodeTexNoise'); ns.inputs['Scale'].default_value=9; ns.inputs['Detail'].default_value=12; cr=nt.nodes.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].position=.38; cr.color_ramp.elements[1].position=.72; cr.color_ramp.elements[0].color=(.012,.011,.01,1); cr.color_ramp.elements[1].color=(.16,.15,.14,1); tc=nt.nodes.new('ShaderNodeTexCoord'); nt.links.new(tc.outputs['Object'],ns.inputs['Vector']); nt.links.new(ns.outputs['Fac'],cr.inputs['Fac']); nt.links.new(cr.outputs['Color'],b.inputs['Base Color']); bm=nt.nodes.new('ShaderNodeBump'); bm.inputs['Strength'].default_value=.9; bm.inputs['Distance'].default_value=.05; nt.links.new(ns.outputs['Fac'],bm.inputs['Height']); nt.links.new(bm.outputs['Normal'],b.inputs['Normal']); me.materials.append(m); sc.collection.objects.link(bpy.data.objects.new('재',me))
M=[o for o in O if o.type=='MESH']; G=M; SUN=[o for o in O if o.type=='LIGHT']; hid=lambda L,v:[setattr(o,'hide_render',v) for o in L]; cam=lambda L,v:[setattr(o,'visible_camera',v) for o in L]
def plane(nm,z,c): me=bpy.data.meshes.new(nm); me.from_pydata([(-60,-60,z),(60,-60,z),(60,60,z),(-60,60,z)],[],[(0,1,2,3)]); m=bpy.data.materials.new(nm); m.use_nodes=True; b=next(x for x in m.node_tree.nodes if x.type=='BSDF_PRINCIPLED'); b.inputs['Base Color'].default_value=(c,c,c,1); b.inputs['Roughness'].default_value=1; b.inputs['Specular IOR Level'].default_value=0; me.materials.append(m); o=bpy.data.objects.new(nm,me); sc.collection.objects.link(o); return o
HO=plane('받침',0,.5); HO.is_holdout=True; WH=plane('흰판',0,.5); WH.hide_render=True
FL=[]
for x,y,z,e,r in((0,0,.35,260,.28),(0,-.1,.95,220,.25),(.05,0,1.6,120,.2),(.55,-.35,.3,50,.15),(-.5,-.4,.3,50,.15)):
    l=bpy.data.lights.new('불빛','POINT'); l.energy=e; l.color=(1,.45,.14); l.shadow_soft_size=r; o=bpy.data.objects.new('불빛',l); sc.collection.objects.link(o); o.location=(x,y,z); FL.append(o); o.hide_render=True
BG=next(q for q in sc.world.node_tree.nodes if q.type=='BACKGROUND'); B0=BG.inputs[1].default_value
r=sc.render; vs=sc.view_settings; KP=(vs.view_transform,vs.look,vs.exposure); c=sc.camera; sc.cycles.use_denoising=True
def shot(f,bx,q,exr=False,spp=SPP):
    x0,x1,y0,y1=bx; w,h=(x1-x0)*q,(y1-y0)*q; c.data.type='ORTHO'; c.data.sensor_fit='AUTO'; c.data.ortho_scale=max(x1-x0,y1-y0)/K; c.data.shift_x=c.data.shift_y=0; c.rotation_mode='XYZ'; c.rotation_euler=(math.pi/2-.5,0,0); bpy.context.view_layer.update(); d=c.matrix_world.to_3x3()@Vector((0,0,-1)); c.location=Vector(((x0+x1)/2/K,-(y0+y1)/2/K/SE_,0))-d*200; c.data.clip_end=900; r.resolution_x,r.resolution_y,r.resolution_percentage=int(w),int(h),100; r.use_border=False; sc.cycles.samples=spp; r.film_transparent=True; r.filepath=f
    if exr: vs.view_transform,vs.look,vs.exposure='Raw','None',0; r.image_settings.file_format='OPEN_EXR'; r.image_settings.color_depth='32'
    else: vs.view_transform,vs.look,vs.exposure=KP; r.image_settings.file_format='PNG'; r.image_settings.color_mode='RGBA'; r.image_settings.color_depth='8'
    bpy.ops.render.render(write_still=True); print('찍음',f[-14:],round(time.time()-T))
def rd(f): i=bpy.data.images.load(f); a=np.empty(len(i.pixels),'f4'); i.pixels.foreach_get(a); a=a.reshape(i.size[1],i.size[0],-1)[::-1].copy(); bpy.data.images.remove(i); return a[...,:3]@np.array([.3,.59,.11],'f4')
def light(on): hid(FL,not on); hid(SUN,on); BG.inputs[1].default_value=0 if on else B0
if A[2:]==['땅빛']: G4=(-220,220,-130,140); light(True); FL[2].location.z=2.2; FL[2].data.energy=260; HO.hide_render=True; WH.hide_render=False; hid(G,False); cam(G,False); shot(OUT+'/땅빛.exr',G4,1,True,160); a=rd(OUT+'/땅빛.exr'); np.save(OUT+'/땅빛.npy',a); print('끝 다',a.shape,float(a.max()),round(time.time()-T)); sys.exit()   # 불이 둘레 땅에 비추는 빛만(firelight.py가 쓴다)
B1=(-90,90,-110,60); B3=(-150,220,-150,100); light(False); shot(OUT+'/색.png',B1,4)
light(True); shot(OUT+'/빛.png',B1,4); light(False)
FR=[o for o in G if o.name.startswith('앞 장작')]; RE=[o for o in G if o not in FR]; hid(RE,True); shot(OUT+'/앞.png',B1,4,False,16); hid(RE,False)
if not LOOK:
    light(False); HO.hide_render=True; WH.hide_render=False; hid(G,True); shot(OUT+'/없음.exr',B3,1,True,96); hid(G,False); cam(G,False); shot(OUT+'/있음.exr',B3,1,True,96); a,b=rd(OUT+'/있음.exr'),rd(OUT+'/없음.exr'); np.save(OUT+'/그늘.npy',(a/np.maximum(b,1e-4)).clip(0,1))
json.dump(dict(몸=B1,그늘=B3),open(OUT+'/칸.json','w',encoding='utf-8'),ensure_ascii=False); print('끝 다',round(time.time()-T))
