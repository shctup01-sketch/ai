from kit import *
# 3안 · 가라앉은 대성당: 물에 잠긴 왕국의 성당을 지나 드라엔의 검은 바위로 들어간다
OUT,SC,SMP=sys.argv[1],float(sys.argv[2]),int(sys.argv[3]); A=.20
c_,s_=math.cos(A),math.sin(A); Q=lambda u,v:(u*c_-v*s_,u*s_+v*c_)          # 성당의 축 (화면과 어긋나게 돌린다)
def hf(X,Y):
    U=X*c_+Y*s_; V=-X*s_+Y*c_; n=fbm(X/7,Y/7,4,1)-.5; r=rid(X/7,Y/7,4,2); h=np.full(X.shape,-2.4)+n*1.4
    fl=ss(8.6,8.2,np.abs(U+n))*ss(-15.5,-15,V+n*3)*ss(17,16.5,V); br=ss(.50,.58,fbm(X/3.4,Y/3.4,4,17)); aisle=ss(2.9,2.3,np.abs(U+1.1*np.sin(V/5))+n*1.2); apse=ss(8.4,7.8,np.abs(U))*ss(6.6,7.6,V+n*1.5)*np.maximum(ss(18.6,17.8,V),ss(3.4,3.0,np.abs(U))*ss(20,19.2,V)); fl=np.maximum(fl,ss(3.4,3.0,np.abs(U))*ss(16,16.6,V)*ss(20,19.2,V)); h=np.maximum(h,(-2.4+2.55*np.maximum(np.maximum(br*.80,aisle),apse))*fl+(-9)*(1-fl))
    st=ss(4.4,3.6,np.abs(U))*ss(-13.6,-14.6,V); h=np.maximum(h,(-2.4+2.55*ss(3.4,2.5,np.abs(U+1.1*np.sin(V/5)*ss(-26,-15,V)+.0)+n*1.6))*st-9*(1-st))
    k=ss(17,21,V+.012*U*U+n*3); h=h*(1-k)+(1.0+7*ss(0,14,V-18)+6*r*ss(20,27,V+.05*np.abs(U)*np.abs(U)*.2))*k; return strata(h,X,Y,1.8,.85)
G=Ground(-36,36,-36,46,hf,.2); X,Y=G.X,G.Y; U=X*c_+Y*s_; V=-X*s_+Y*c_; Z=G.z; nn=fbm(X/2,Y/2,3,8)-.5; T=((np.floor(U/1.25)+np.floor(V/1.25))%2); fl=(np.abs(U)<8.6)&(V>-15.5)&(V<19.4)|(np.abs(U)<4.4)&(V<-15)
from scipy import ndimage as ndi
fr=np.minimum(np.abs((U/1.25)%1-.5),np.abs((V/1.25)%1-.5)); joint=ss(.40,.48,np.maximum(np.abs((U/1.25)%1-.5),np.abs((V/1.25)%1-.5)))
G.paint((64,66,66),(78,78,76),(60,58,66),slope=(.5,1.1),extra=((fl*.95,(122,118,110)),(fl*T*.55,(92,90,90)),(fl*joint*.6,(50,50,48)),(fl*ss(.52,.66,fbm(X/3,Y/3,4,21))*.6,(74,84,62)),(ss(.12,-.4,G.H)*.7,(48,58,54)))); G.build(mat('ground',(0,0,0),vc=True,edge=.4,vary=.2,rough=.55,spec=.5))
water(-.28,-70,70,-60,60,(22,48,54),rough=.05,amp=.03)
S=STONE(); D=DSTONE()
def pier(u,v,h,broken=False):
    x,y=Q(u,v); B=Mesh(); B.prism(x,y,-3,1.05,1.0,3.5,8,A+.39); B.prism(x,y,.5,.72,.68,h,8,A+.39,.0 if not broken else .22)
    for i in range(4): a=A+i*math.pi/2; B.prism(x+math.cos(a)*.66,y+math.sin(a)*.66,.5,.22,.20,h*(1 if not broken else R.uniform(.6,.95)),6)
    if not broken: B.prism(x,y,.5+h,.75,1.15,.7,8,A+.39)
    B.make('pier',S,.04); roundfoot('pier',x,y,1.05)
def rib(p,q,z,rise,w=.6,cut=(0,1)):
    B=Mesh(); n=14
    for i in range(n):
        t0,t1=i/n,(i+1)/n
        if t0<cut[0] or t1>cut[1]: continue
        f=lambda t:z+rise*(1-abs(2*t-1)**1.8); a=[(p[0]+(q[0]-p[0])*t,p[1]+(q[1]-p[1])*t,f(t)) for t in(t0,t1)]; an=math.atan2(q[1]-p[1],q[0]-p[0]); ox,oy=-math.sin(an)*w/2,math.cos(an)*w/2; V_=[]
        for (x,y,zz) in a: V_+=[(x-ox,y-oy,zz-.35),(x+ox,y+oy,zz-.35),(x+ox,y+oy,zz+.35),(x-ox,y-oy,zz+.35)]
        B.add(V_,[(0,1,2,3),(7,6,5,4),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)])
    o=B.make('rib',S,.03); import bmesh; b=bmesh.new(); b.from_mesh(o.data); bmesh.ops.recalc_face_normals(b,faces=b.faces); b.to_mesh(o.data); b.free()
VS=[-11.5,-6.5,-1.5,3.5,8.5]; br={(-1,0),(1,1),(1,0),(-1,2)}
for i,v in enumerate(VS):
    for e in(-1,1): pier(e*5.0,v,2.2+R.uniform(0,1.6) if (e,i) in br else 8.2,(e,i) in br)
for i,v in enumerate(VS):
    ok=[(e,i) not in br for e in(-1,1)]
    if all(ok): rib(Q(-5,v),Q(5,v),9.2,4.2)
    elif ok[0]: rib(Q(-5,v),Q(5,v),9.2,4.2,cut=(0,.34))
    elif ok[1]: rib(Q(-5,v),Q(5,v),9.2,4.2,cut=(.62,1))
    for e in(-1,1):
        if i+1<len(VS) and (e,i) not in br and (e,i+1) not in br: rib(Q(e*5,v),Q(e*5,VS[i+1]),9.0,2.2)
# 바깥벽: 창 구멍이 난 벽이 들쭉날쭉 남아 있다
for e in(-1,1):
    for i in range(6):
        v=-13.6+i*5; hh=[3.0,1.6,5.2,8.6,9.8,10.6][i]*(1 if e<0 else .82); x,y=Q(e*9.4,v)
        if e>0 and i in(0,1): 
            wall(*Q(e*9.4,v-1.5),*Q(e*9.4,v+1.5),-.3,1.4,1.4,S,broken=lambda q:.9-.6*abs(q-.4),cren=False,name='nave-wall'); continue
        if hh>4.6: arch(x,y,-.3,1.7,hh*.62,1.4,hh,4.9,A+math.pi/2,S,name='nave-wall'); 
        else: wall(*Q(e*9.4,v-2.4),*Q(e*9.4,v+2.4),-.3,hh,1.4,S,broken=lambda q:.95-.45*abs(math.sin(q*7)),cren=False,name='nave-wall')
        if hh>4.6: x2,y2=Q(e*10.9,v+2.5); B=Mesh(); B.box(x2,y2,-3,1.7,1.1,3+hh*.72,A,0,.8); B.make('butt',S,.05); rectfoot('buttress',x2,y2,1.7,1.1,A,True)
# 안쪽 벽: 큰 장미창
W_=Mesh(); x,y=Q(0,16.2)
rw=3.3; cz=8.4
for i in range(24):
    a0=i*math.pi/12; 
    for r_ in(rw,): B=W_; px,pz=math.cos(a0)*r_,math.sin(a0)*r_; X_,Y_=x+px*c_,y+px*s_; B.box(X_,Y_,cz+pz-.35,.95,1.5,.7,A)
for i in range(8): 
    a0=i*math.pi/4+.39
    for q in np.linspace(.5,3.0,7): px,pz=math.cos(a0)*q,math.sin(a0)*q; W_.box(x+px*c_,y+px*s_,cz+pz-.2,.42,.4,.42,A)
for i in range(12): a0=i*math.pi/6; px,pz=math.cos(a0)*1.5,math.sin(a0)*1.5; W_.box(x+px*c_,y+px*s_,cz+pz-.2,.55,.4,.42,A)
for i in range(38):
    u=-9.5+i*.5+.25; top=13.8-.42*abs(u)-(2.6*max(0,math.sin(u*1.7+1)) if u>3 else 0)
    if abs(u)<rw+.1: z0=cz+math.sqrt(max(0,(rw+.2)**2-u*u)); X_,Y_=x+u*c_,y+u*s_; W_.box(X_,Y_,z0,.52,1.4,max(.3,top-z0),A); z1=cz-math.sqrt(max(0,(rw+.2)**2-u*u)); zb=4.6 if abs(u)<1.7 else -.3; W_.box(X_,Y_,zb-(3 if zb<0 else 0),.52,1.4,max(.2,z1-zb+(3 if zb<0 else 0)),A)
    else: W_.box(x+u*c_,y+u*s_,-3,.52,1.4,top+3,A)
W_.make('rose',S,.02)
for e in(-1,1): rectfoot('rose-wall',*Q(e*5.7,16.2),7.6,1.4,A)
gl=bpy.data.objects.new('g',bpy.data.lights.new('g','AREA')); sc.collection.objects.link(gl); gl.location=(*Q(0,19.5),9.6); gl.rotation_euler=Vector((Q(0,-1)[0],Q(0,-1)[1],-.75)).to_track_quat('-Z','Y').to_euler(); gl.data.energy=1500; gl.data.size=5; gl.data.color=(.55,.80,1); gl.visible_camera=False
# 검은 바위로 오르는 문과 계단
stairs(*Q(0,18.4),.2,3.4,5,5,A+math.pi/2,BLACK(),ruin=True)
# 제단과 물에 잠긴 석상
x,y=Q(5.4,12.4); B=Mesh(); B.box(x,y,-.6,3.6,2.4,1.1,A); B.box(x,y,.5,2.6,1.2,.8,A); B.make('altar',D,.06); rectfoot('altar',x,y,3.6,2.4,A)
for u,v in((-2.7,8.6),(2.7,8.6)): x,y=Q(u,v); brazier(x,y,max(-.2,Z(x,y)),190)
def statue(u,v,lean_):
    x,y=Q(u,v); B=Mesh(); B.box(x,y,-3,1.7,1.7,3.9,A); B.prism(x,y,.9,.62,.42,2.2,8); B.prism(x,y,3.1,.42,.5,.5,8); B.prism(x,y,3.7,.26,.24,.5,8); B.box(x,y-.5,1.6,.16,.16,2.0,A); B.make('statue',D,.06); rectfoot('statue',x,y,1.7,1.7,A)
statue(-7.3,1.0,0); statue(7.3,6.0,0)
rubble(G,*Q(4.6,-9),3.4,30,S,(.3,1.3)); rubble(G,*Q(-5,-11),3.0,24,S,(.3,1.2)); rubble(G,*Q(-4.8,-1.2),2.4,16,S,(.25,1.0)); rubble(G,*Q(6,-4),2.6,16,S,(.25,.9))
torch(*Q(-4.1,3.2),4.2,120); torch(*Q(4.1,8.2),4.2,120)
for i in range(60):
    x=R.uniform(-31,31); y=R.uniform(-26,34); u=x*c_+y*s_; v=-x*s_+y*c_
    if abs(u)<12.5 and v<24 or abs(u)<5 or not clear(x,y,2): continue
    z=Z(x,y); rock(x,y,max(z,-1.7),R.uniform(.8,2.6),mat('brk',(72,70,78),bump='rock',vary=.3))
hero(*Q(-.4,-12.2),.1,4); hero(*Q(-.9,3.6),.1,4); hero(*Q(1.3,1.4),.1,3)
light(2.7,sky=(.40,.56,.72),skye=1.05,elev=47,suncol=(1,.90,.78)); shoot(OUT,0,4.2,4.6,2200,1400,38,SMP,SC,.75)
