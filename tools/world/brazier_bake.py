# 길가의 쇠화로 여섯: 방향, 키, 기울기, 둘레의 물건이 저마다 다르다. 꺼진 몸 / 불빛만 받은 몸 / 그늘
#   blender <야영지 불자리 장면> -b -P braz.py -- <나갈 폴더> <샘플> <쇠화로 glb> [look]
import bpy,sys,math,json,time,random,numpy as np; from mathutils import Vector,Matrix
A=sys.argv[sys.argv.index('--')+1:]; OUT=A[0]; SPP=int(A[1]); LOOK=len(A)>3; T=time.time(); K=40.84; SE_=.47943; sc=bpy.context.scene; O=bpy.data.objects
try:
    p=bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type='OPTIX'; p.get_devices(); [setattr(d,'use',d.type!='CPU') for d in p.devices]; sc.cycles.device='GPU'
except Exception as e: print('gpu',e)
SRC={}
for o in list(O):
    if o.type!='MESH': continue
    if max(o.dimensions)>50 or o.name.startswith('stone_fire_pit'): O.remove(o); continue
    k=next((k for k in('곧은 장작','숯','dry_','bark_','fern','grass','nettle','rock_moss','namaqualand_stones','namaqualand_rocks','namaqualand_boulders') if o.name.startswith(k)),None); SRC.setdefault(k,[]).append(o); o.hide_render=True
for L in SRC.values(): L.sort(key=lambda o:o.name)
# 쇠화로
n0=set(O); bpy.ops.import_scene.gltf(filepath=A[2]); IR=next(o for o in O if o not in n0 and o.type=='MESH'); bpy.context.view_layer.update(); W0=IR.matrix_world.copy(); co=np.empty(len(IR.data.vertices)*3,'f4'); IR.data.vertices.foreach_get('co',co); co=co.reshape(-1,3)@np.array(W0.to_3x3()).T+np.array(W0.translation); lo,hi=co.min(0),co.max(0); mid=(lo+hi)/2
N0=Matrix.Translation((-mid[0],-mid[1],-lo[2]))@W0; N0=Matrix.Scale(1/(hi[2]-lo[2]),4)@N0; print('폭/키',(hi-lo)/(hi[2]-lo[2])); IR.parent=None; IR.hide_render=True
mt=IR.data.materials[0]; nt=mt.node_tree; bs=next(x for x in nt.nodes if x.type=='BSDF_PRINCIPLED'); N=nt.nodes.new; lk=nt.links.new; src=bs.inputs['Base Color'].links[0].from_socket
sp=N('ShaderNodeSeparateColor'); lk(src,sp.inputs[0]); mx=N('ShaderNodeMath'); mx.operation='MAXIMUM'; lk(sp.outputs[1],mx.inputs[0]); lk(sp.outputs[2],mx.inputs[1]); df=N('ShaderNodeMath'); df.operation='SUBTRACT'; lk(sp.outputs[0],df.inputs[0]); lk(mx.outputs[0],df.inputs[1]); rm=N('ShaderNodeMapRange'); rm.inputs[1].default_value=.07; rm.inputs[2].default_value=.3; lk(df.outputs[0],rm.inputs[0]); RED=rm.outputs[0]
geo=N('ShaderNodeNewGeometry'); tc=N('ShaderNodeTexCoord'); no=N('ShaderNodeTexNoise'); no.inputs['Scale'].default_value=28; no.inputs['Detail'].default_value=6; lk(tc.outputs['Object'],no.inputs['Vector'])
sg=N('ShaderNodeSeparateXYZ'); lk(tc.outputs['Object'],sg.inputs[0]); inv=np.array(W0.inverted().to_3x3()); print('축',inv.round(2).tolist())
# 숯 자리: 그릇 안(위쪽 1/4, 테두리 안쪽)이면서 위를 보는 곳
ax=int(np.argmax(np.abs(inv@np.array([0,0,1])))); cl=co; lc=np.empty(len(IR.data.vertices)*3,'f4'); IR.data.vertices.foreach_get('co',lc); lc=lc.reshape(-1,3); up=lc[:,ax]*np.sign(inv[ax][2]); h=(cl[:,2]-lo[2])/(hi[2]-lo[2]); rr=np.hypot(cl[:,0]-mid[0],cl[:,1]-mid[1])/(hi[2]-lo[2]); R0=rr[h>.9].max()
bed=np.median(h[(h>.72)&(rr<R0*.45)]); print('테두리',round(float(R0),3),'숯 높이',round(float(bed),3))
at=IR.data.attributes.new('bed','FLOAT','POINT'); m=((h>.70)&(rr<R0*.84)).astype('f4')*np.clip((R0*.86-rr)/(R0*.08),0,1); nz=np.empty(len(lc)*3,'f4'); IR.data.vertices.foreach_get('normal',nz); nz=(nz.reshape(-1,3)@np.array(W0.to_3x3()).T); nz/=np.linalg.norm(nz,axis=1,keepdims=True)+1e-9; m*=(nz[:,2]>-.2); at.data.foreach_set('value',m.astype('f4'))
an=N('ShaderNodeAttribute'); an.attribute_name='bed'
ash=N('ShaderNodeValToRGB'); ash.color_ramp.elements[0].position=.41; ash.color_ramp.elements[0].color=(.022,.020,.019,1); ash.color_ramp.elements[1].position=.74; ash.color_ramp.elements[1].color=(.115,.106,.097,1); lk(no.outputs['Fac'] if 'Fac' in no.outputs else no.outputs[0],ash.inputs[0])
m1=N('ShaderNodeMix'); m1.data_type='RGBA'; m1.inputs[0].default_value=0; mw=N('ShaderNodeMath'); mw.operation='MAXIMUM'; mw.use_clamp=True; lk(an.outputs['Fac'],mw.inputs[0]); lk(RED,mw.inputs[1]); lk(mw.outputs[0],m1.inputs[0]); rn=N('ShaderNodeTexNoise'); rn.inputs['Scale'].default_value=9; rn.inputs['Detail'].default_value=8; lk(tc.outputs['Object'],rn.inputs['Vector']); rr_=N('ShaderNodeValToRGB'); rr_.color_ramp.elements[0].position=.42; rr_.color_ramp.elements[0].color=(.30,.28,.27,1); rr_.color_ramp.elements[1].position=.7; rr_.color_ramp.elements[1].color=(.62,.34,.2,1); lk(rn.outputs[0],rr_.inputs[0]); mu=N('ShaderNodeMix'); mu.data_type='RGBA'; mu.blend_type='MULTIPLY'; mu.inputs[0].default_value=1; lk(src,mu.inputs[6]); lk(rr_.outputs[0],mu.inputs[7]); lk(mu.outputs[2],m1.inputs[6]); lk(ash.outputs[0],m1.inputs[7])
rf=N('ShaderNodeMath'); rf.operation='MAXIMUM'; lk(an.outputs['Fac'],rf.inputs[0]); rf.inputs[1].default_value=0
lk(m1.outputs[2],bs.inputs['Base Color']); em=N('ShaderNodeMix'); em.data_type='RGBA'; lk(RED,em.inputs[0]); em.inputs[6].default_value=(0,0,0,1); em.inputs[7].default_value=(1,.2,.028,1)
for l in list(bs.inputs['Emission Color'].links): nt.links.remove(l)
lk(em.outputs[2],bs.inputs['Emission Color']); EMI=bs.inputs['Emission Strength']; [nt.links.remove(l) for l in list(EMI.links)]; EMI.default_value=0
if bs.inputs['Metallic'].links:
    mm=N('ShaderNodeMath'); mm.operation='MULTIPLY'; iv=N('ShaderNodeMath'); iv.operation='SUBTRACT'; iv.inputs[0].default_value=1; lk(an.outputs['Fac'],iv.inputs[1]); s0=bs.inputs['Metallic'].links[0].from_socket; lk(s0,mm.inputs[0]); lk(iv.outputs[0],mm.inputs[1]); lk(mm.outputs[0],bs.inputs['Metallic'])
if 1:
    L_=bs.inputs['Roughness'].links; s0=L_[0].from_socket if L_ else None; ro=N('ShaderNodeMath'); ro.operation='MAXIMUM'; ro.inputs[1].default_value=.62
    if s0: lk(s0,ro.inputs[0]); lk(ro.outputs[0],bs.inputs['Roughness'])
    else: bs.inputs['Roughness'].default_value=.7
# 다 탄 장작: 같은 장작에 그을음
wd=SRC['곧은 장작'][0].data.materials[0]; ch=wd.copy(); ch.name='탄 장작'; b2=next(x for x in ch.node_tree.nodes if x.type=='BSDF_PRINCIPLED'); q=ch.node_tree.nodes.new('ShaderNodeMix'); q.data_type='RGBA'; q.inputs[0].default_value=.86; s0=b2.inputs['Base Color'].links[0].from_socket; n2=ch.node_tree.nodes.new('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value=16; r2=ch.node_tree.nodes.new('ShaderNodeValToRGB'); r2.color_ramp.elements[0].position=.45; r2.color_ramp.elements[0].color=(.012,.011,.010,1); r2.color_ramp.elements[1].position=.72; r2.color_ramp.elements[1].color=(.20,.19,.18,1); ch.node_tree.links.new(n2.outputs[0],r2.inputs[0]); ch.node_tree.links.new(s0,q.inputs[6]); ch.node_tree.links.new(r2.outputs[0],q.inputs[7]); ch.node_tree.links.new(q.outputs[2],b2.inputs['Base Color'])
w2=wd.copy(); w2.name='마른 장작'; b3=next(x for x in w2.node_tree.nodes if x.type=='BSDF_PRINCIPLED'); g3=w2.node_tree.nodes.new('ShaderNodeBrightContrast') if 0 else w2.node_tree.nodes.new('ShaderNodeMix'); g3.data_type='RGBA'; g3.blend_type='ADD'; g3.inputs[0].default_value=1; s3=b3.inputs['Base Color'].links[0].from_socket; w2.node_tree.links.new(s3,g3.inputs[6]); w2.node_tree.links.new(s3,g3.inputs[7]); w2.node_tree.links.new(g3.outputs[2],b3.inputs['Base Color'])
CUR=[]
def put(src,M,mat=None):
    o=src.copy(); 
    if mat: o.data=o.data.copy(); o.data.materials.clear(); o.data.materials.append(mat)
    sc.collection.objects.link(o); o.parent=None; o.hide_render=False; o.matrix_world=M; CUR.append(o); return o
def base(o): d=np.array([list(c) for c in o.bound_box]); return Vector((d.min(0)+d.max(0))/2),d.max(0)-d.min(0)
def thing(k,x,y,size,rz,R,sink=.15):           # size: 가장 긴 변 m, 땅에 조금 묻는다
    L=SRC[k]; o=L[R.randrange(len(L))]; c,d=base(o); s=size/max(d); q=Matrix.Rotation(rz,4,'Z')@Matrix.Rotation(o.rotation_euler.x if k!='곧은 장작' else 0,4,'X')@Matrix.Scale(s,4)@Matrix.Translation(-c); pts=[q@Vector(v) for v in o.bound_box]; z=-min(p.z for p in pts); ht=max(p.z for p in pts)+z; return put(o,Matrix.Translation((x,y,z-ht*sink))@q)
def stick(x,y,z,L_,thick,az,tilt,R,mat=w2):  # 밑동이 (x,y,z), az 쪽으로 누워 tilt만큼 들림
    o=SRC['곧은 장작'][R.randrange(len(SRC['곧은 장작']))]; c,d=base(o); i=int(np.argmax(d)); q=Matrix.Rotation(az,4,'Z')@Matrix.Rotation(-tilt,4,'Y')@Matrix.Rotation(R.uniform(0,6.28),4,'X')@Matrix.Diagonal((L_/d[0],thick/d[1],thick/d[2],1))@Matrix.Translation((d[0]/2-c[0],-c[1],-c[2])); return put(o,Matrix.Translation((x,y,z))@q,mat)
V=[dict(r=8,h=1.60,t=(0,0),inn=2,out='오른'),dict(r=52,h=1.76,t=(2.5,120),inn=0,out='돌'),dict(r=31,h=1.50,t=(4,-60),inn=3,out='왼'),dict(r=73,h=1.66,t=(1.5,30),inn=1,out='쏟음'),dict(r=18,h=1.54,t=(5.5,160),inn=0,out='괸돌'),dict(r=62,h=1.82,t=(2,-120),inn=2,out='기댐')]
def build(i):
    for o in CUR: O.remove(o)
    CUR.clear(); v=V[i]; R=random.Random(40+i); H=v['h']; ta=math.radians(v['t'][1]); TL=Matrix.Rotation(math.radians(v['t'][0]),4,Vector((math.cos(ta),math.sin(ta),0))); B=Matrix.Translation((0,0,-.03))@TL@Matrix.Scale(H,4)@Matrix.Rotation(math.radians(v['r']),4,'Z'); put(IR,B@N0); rim=R0*H; c=B@Vector((0,0,float(bed)))
    for k in range(v['inn']): a=R.uniform(0,6.28) if k==0 else a+R.uniform(1.6,2.6); L_=rim*R.uniform(1.25,1.6); stick(c.x+rim*.62*math.cos(a),c.y+rim*.62*math.sin(a),c.z+.015,L_,rim*R.uniform(.2,.27),a+math.pi+R.uniform(-.3,.3),R.uniform(.12,.34),R,ch)
    for k in range(7): a,r=R.uniform(0,6.28),rim*.6*math.sqrt(R.random()); s=thing('숯',c.x+r*math.cos(a),c.y+r*math.sin(a),rim*R.uniform(.16,.27),R.uniform(0,6.28),R); s.data=s.data.copy(); s.data.materials.clear(); s.data.materials.append(ch); s.location.z+=c.z-.01
    o=v['out']; g=lambda k,x,y,s: thing(k,x,y,s,R.uniform(0,6.28),R)
    if o=='오른': stick(.5,-.42,.07,.78,.13,.35,0,R); stick(.46,-.24,.07,.72,.12,.15,.02,R); stick(.58,-.33,.17,.7,.12,.5,.0,R)
    if o=='왼': stick(-1.12,-.3,.06,.7,.12,-.2,0,R); stick(-1.02,-.12,.06,.62,.11,.25,0,R); g('bark_',-.6,-.45,.3); g('bark_',-.95,-.5,.22)
    if o=='돌': [g('namaqualand_rocks',x,y,s) for x,y,s in((.52,.1,.3),(.64,-.1,.22),(-.5,-.28,.26),(.3,-.42,.18),(-.62,-.1,.16))]
    if o=='괸돌': [g('rock_moss',x,y,s) for x,y,s in((-.43,-.3,.34),(-.58,-.16,.24),(.5,-.05,.26))]; g('namaqualand_stones',.55,-.3,.3)
    if o=='쏟음':
        for k in range(13): a=R.gauss(-.9,.42); r=.34+.62*R.random(); s=thing('숯',r*math.cos(a),r*math.sin(a),R.uniform(.05,.13),R.uniform(0,6.28),R); s.data=s.data.copy(); s.data.materials.clear(); s.data.materials.append(ch)
        stick(.35,-.62,.05,.44,.1,-.3,0,R,ch)
    if o=='기댐': stick(.72,-.34,.04,1.12,.13,2.72,.98,R); stick(-.9,-.34,.06,.74,.13,.3,0,R); g('bark_',.5,-.5,.26)
    for k in range(5): a=R.uniform(0,6.28); g(R.choice(('grass','grass','fern','dry_','nettle')),.5*math.cos(a)*R.uniform(.8,1.5),.42*math.sin(a)*R.uniform(.8,1.5),R.uniform(.22,.38))
    bpy.context.view_layer.update(); w=B@Vector((0,0,float(bed))); FL[0].location=w+Vector((0,0,.34)); FL[1].location=w+Vector((0,-.02,.62)); return [round(-w.x*-K,2),round(-w.y*K*SE_-w.z*K*math.cos(.5),2),round(float(rim),3),round(w.z,3)]
SUN=[o for o in O if o.type=='LIGHT']; FL=[]
for e,r in((46,.16),(30,.14)):
    l=bpy.data.lights.new('불빛','POINT'); l.energy=e; l.color=(1,.45,.14); l.shadow_soft_size=r; o=O.new('불빛',l); sc.collection.objects.link(o); o.hide_render=True; FL.append(o)
def plane(nm,z,c): me=bpy.data.meshes.new(nm); me.from_pydata([(-60,-60,z),(60,-60,z),(60,60,z),(-60,60,z)],[],[(0,1,2,3)]); m=bpy.data.materials.new(nm); m.use_nodes=True; next(x for x in m.node_tree.nodes if x.type=='BSDF_PRINCIPLED').inputs['Base Color'].default_value=(c,c,c,1); me.materials.append(m); o=O.new(nm,me); sc.collection.objects.link(o); return o
HO=plane('받침',0,.5); HO.is_holdout=True; WH=plane('흰판',0,.5); WH.hide_render=True
BG=next(q for q in sc.world.node_tree.nodes if q.type=='BACKGROUND'); B0=BG.inputs[1].default_value
r=sc.render; vs=sc.view_settings; KP=(vs.view_transform,vs.look,vs.exposure); c=sc.camera; sc.cycles.use_denoising=True
def shot(f,bx,q,exr=False,spp=SPP):
    x0,x1,y0,y1=bx; w,h=(x1-x0)*q,(y1-y0)*q; c.data.type='ORTHO'; c.data.sensor_fit='AUTO'; c.data.ortho_scale=max(x1-x0,y1-y0)/K; c.data.shift_x=c.data.shift_y=0; c.rotation_mode='XYZ'; c.rotation_euler=(math.pi/2-.5,0,0); bpy.context.view_layer.update(); d=c.matrix_world.to_3x3()@Vector((0,0,-1)); c.location=Vector(((x0+x1)/2/K,-(y0+y1)/2/K/SE_,0))-d*200; c.data.clip_end=900; r.resolution_x,r.resolution_y,r.resolution_percentage=int(w),int(h),100; r.use_border=False; sc.cycles.samples=spp; r.film_transparent=True; r.filepath=f
    if exr: vs.view_transform,vs.look,vs.exposure='Raw','None',0; r.image_settings.file_format='OPEN_EXR'; r.image_settings.color_depth='32'
    else: vs.view_transform,vs.look,vs.exposure=KP; r.image_settings.file_format='PNG'; r.image_settings.color_mode='RGBA'; r.image_settings.color_depth='8'
    bpy.ops.render.render(write_still=True); print('찍음',f[-14:],round(time.time()-T))
def rd(f): i=bpy.data.images.load(f); a=np.empty(len(i.pixels),'f4'); i.pixels.foreach_get(a); a=a.reshape(i.size[1],i.size[0],-1)[::-1].copy(); bpy.data.images.remove(i); return a[...,:3]@np.array([.3,.59,.11],'f4')
def light(on): [setattr(o,'hide_render',not on) for o in FL]; [setattr(o,'hide_render',on) for o in SUN]; BG.inputs[1].default_value=0 if on else B0; EMI.default_value=6 if on else 0
if A[3:]==['땅빛']:   # 불이 둘레 땅에 비추는 빛만(firelight.py가 쓴다)
    G4=(-140,140,-80,90); light(True); EMI.default_value=0; HO.hide_render=True; WH.hide_render=False
    for i in range(len(V)):
        build(i); FL[1].location.z+=.35; [setattr(o,'visible_camera',False) for o in CUR]; shot(OUT+f'/{i}_땅빛.exr',G4,1,True,160); np.save(OUT+f'/{i}_땅빛.npy',rd(OUT+f'/{i}_땅빛.exr'))
    sys.exit()
B1=(-60,60,-90,34); B3=(-110,150,-90,60); J={}
for i in range(len(V)):
    J[i]=build(i); light(False); shot(OUT+f'/{i}_색.png',B1,4)
    light(True); shot(OUT+f'/{i}_빛.png',B1,4); light(False)
    if not LOOK:
        HO.hide_render=True; WH.hide_render=False; [setattr(o,'hide_render',True) for o in CUR]
        if i==0: shot(OUT+'/없음.exr',B3,1,True,96)
        [(setattr(o,'hide_render',False),setattr(o,'visible_camera',False)) for o in CUR]; shot(OUT+f'/{i}_있음.exr',B3,1,True,96); a,b=rd(OUT+f'/{i}_있음.exr'),rd(OUT+'/없음.exr'); np.save(OUT+f'/{i}_그늘.npy',(a/np.maximum(b,1e-4)).clip(0,1)); [setattr(o,'visible_camera',True) for o in CUR]; HO.hide_render=False; WH.hide_render=True
json.dump(dict(몸=B1,그늘=B3,불=J),open(OUT+'/칸.json','w',encoding='utf-8'),ensure_ascii=False); print('끝 다',round(time.time()-T))
