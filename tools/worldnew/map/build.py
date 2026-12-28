import sys,json,importlib,numpy as np
from scipy import ndimage as ndi
from engine import *
from lands import T
def finish(name,s,plan,land):
    """regions, walkable ground, roads, colours -> npz for the picture and a json of the numbers"""
    R=plan['regions']; rid=s.regions([r['seed'] for r in R],land); s.rid=rid
    for i,r in enumerate(R):   # what each land's ground does by itself
        m=ndi.gaussian_filter((rid==i).astype(float),5)*(s.water==0)*np.clip(1-s.ridge*2,0,1); th=r['th']
        n=fbm(s.X/80,s.Z/80,4,40+i)-.5
        if th=='dune': s.H+=m*9*(1-np.abs(((s.X*.8+s.Z*.6+60*fbm(s.X/160,s.Z/160,3,5))/70)%1*2-1))**1.4
        elif th=='red': b=fbm(s.X/150,s.Z/150,4,61); s.H+=m*(26*ss(.55,.575,b)+20*ss(.64,.665,b))
        elif th in('marsh','swamp'): s.H+=m*(-1.2+4*n); p=(fbm(s.X/42,s.Z/42,3,71+i)>.615)&(m>.55); s.water[p]=2
        elif th=='rocky': b=fbm(s.X/110,s.Z/110,4,63); s.H+=m*(14*ss(.55,.6,b)+10*n)
        elif th=='ash': b=ridged(s.X/170,s.Z/170,3,64); s.H+=m*(24*ss(.62,.72,b)+10*n)
        elif th=='snow': s.H+=m*(18*ridged(s.X/140,s.Z/140,4,66)**2+8*n)
        elif th=='volc': s.H+=m*(12*ridged(s.X/100,s.Z/100,4,67)**2+8*n)
        elif th=='crystal': b=fbm(s.X/130,s.Z/130,3,68); s.H+=m*(11*ss(.5,.53,b)+8*ss(.6,.63,b))
        else: s.H+=m*(16*n+6)
    for a in plan.get('pads',[]):   # flat ground for towns, castles, boss grounds
        d=np.hypot(s.Xw-a[0],s.Zw-a[1]); k=1-ss(a[2]*.75,a[2]*1.5,d); h0=np.average(s.H,weights=(d<a[2])+1e-9) if len(a)<4 else a[3]; ok=(s.water==0)|(len(a)>4); s.H=np.where(ok,s.H*(1-k)+h0*k,s.H); s.ridge*=1-k
    walk=land&(s.water!=1)&(s.water!=3)&(s.slope(1.2)<.62)&(s.ridge<.42)
    P=dict(plan['sites']); roads=s.roads([(P[a],P[b]) for a,b in plan['links']],land); rd=np.full(s.X.shape,999.)
    pts=np.vstack(roads); rd=cKDTree(pts).query(np.c_[s.X.ravel(),s.Z.ravel()])[0].reshape(s.X.shape); walk|=(rd<5)&land
    lab,n=ndi.label(walk,np.ones((3,3))); size=np.bincount(lab.ravel()); size[0]=0
    def at(p): j,i=int(p[1]/C),int(p[0]/C); q=lab[max(0,j-6):j+7,max(0,i-6):i+7].ravel(); return int(q[size[q].argmax()])
    comp={k:at(p) for k,p in P.items()}; g=list(range(n+1))
    def f(a):
        while g[a]!=a: a=g[a]
        return a
    nm={tuple(p):k for k,p in P.items()}
    for a,b in plan.get('sea',[]): g[f(comp[nm[tuple(a)]])]=f(comp[nm[tuple(b)]])     # a bridge or a boat joins two pieces of land
    root=f(comp['하르벤']); ok=[q for q in range(1,n+1) if f(q)==root]; main=np.isin(lab,ok); s.walk=main; lost=float((walk&~main).sum()*C*C/1e4)
    # numbers: size of each land, does its border lie on something real, can every place be reached
    st=[]; b=np.zeros(rid.shape,bool); v=(rid[:,1:]!=rid[:,:-1])&land[:,1:]; h=(rid[1:]!=rid[:-1])&land[1:]; b[:,1:]|=v; b[1:]|=h
    real=ndi.maximum_filter((s.ridge>.18)|(s.water>0)|(s.slope(1.2)>.5),5); 
    for i,r in enumerate(R): st.append(dict(n=r['n'],lv=r['lv'],ha=round(float((main&(rid==i)).sum()*C*C/1e4),1)))
    info=dict(regions=st,walk_km2=round(float(main.sum()*C*C/1e6),2),land_km2=round(float(land.sum()*C*C/1e6),2),border_on_land_form=round(float((b&real).sum()/b.sum()),3),
      reach={k:f(q)==root and q>0 for k,q in comp.items()},cut_off_ha=round(lost,1),road_km=round(sum(np.hypot(*np.diff(q,axis=0).T).sum() for q in roads)/1000,1))
    print(json.dumps(info,ensure_ascii=False,indent=0)); json.dump(info,open(name+'.json','w'),ensure_ascii=False)
    rt=[]; nmx=[(x,y) for x,y in plan.get('sea',[])]; q=np.where(rd<7,.12,3.)+np.where(s.water>0,2.,0)+60*(s.slope(2)>.7)+300*(~land)*(rd>7)
    for a,c_ in zip(plan['route'],plan['route'][1:]):
        A_,B_=P[a],P[c_]
        if (A_,B_) in nmx or (B_,A_) in nmx: rt.append(('sea',np.array([A_,B_],float))); continue
        G=s.graph(q); _,pr=dijkstra(G,directed=False,indices=s.cell(*A_),return_predecessors=True); k=s.cell(*B_); L=[]
        while k>=0: L.append(k); k=pr[k]
        L=np.array(L[::-1]); rt.append(('road',np.c_[(L%s.nx+.5)*C,(L//s.nx+.5)*C]))
    # colours
    K=len(R); W=np.stack([ndi.gaussian_filter((rid==i).astype(np.float32),4) for i in range(K)]); j=(fbm(s.X/38,s.Z/38,4,90)-.5); W=np.clip(W+j*.25*(W>.03),0,None)**2.2; W/=W.sum(0)+1e-6
    n1=ss(.35,.65,fbm(s.X/70,s.Z/70,5,91))[...,None]; n2=fbm(s.X/17,s.Z/17,3,92)[...,None]; col=0; rock=0; tree=0
    kinds=['broad','conif','dead']; TD=np.zeros((3,)+s.X.shape,np.float32)
    for i,r in enumerate(R):
        t=T[r['th']]; w=W[i][...,None]; col=col+w*(np.array(t[0])*(1-n1)+np.array(t[1])*n1); rock=rock+w*np.array(t[2]); TD[kinds.index(t[3])]+=W[i]*t[4]
    sl=s.slope(.7)[...,None]; col=col*(.86+.28*n2); k=ss(.42,.85,sl+.25*(n2-.5)); k=np.maximum(k,.75*ss(.15,.5,s.ridge)[...,None]); col=col*(1-k)+rock*(.8+.4*n2)*k
    sd=ndi.distance_transform_edt(s.water!=1)*C; sh=(1-ss(6,22,sd))[...,None]*.7*(sl<.5); th=np.array([r['th'] in('volc','blight','ash','snow') for r in R])[rid][...,None]; col=col*(1-sh)+np.where(th,col*.8,np.array([176,160,120]))*sh
    snowy=ss(plan.get('snow',400)-40,plan.get('snow',400)+30,s.H+60*(n2[...,0]-.5))[...,None]*(1-ss(.9,1.5,sl)); col=col*(1-snowy)+np.array([222,228,236])*snowy
    r2=(1-ss(2.5,6.5,rd))[...,None]*.75*(s.water==0)[...,None]; col=col*(1-r2)+np.array([188,164,122])*.92*r2
    gm=ss(.42,.6,fbm(s.X/85,s.Z/85,4,95)); TD=TD*(.15+1.6*gm)*main*ss(7,14,rd)*(sl[...,0]<.5)+TD*.5*(~main)*land*(sl[...,0]<1.2)*(s.H<plan.get('snow',400))
    for a in plan.get('pads',[]): TD*=ss(a[2]*.8,a[2]*1.2,np.hypot(s.Xw-a[0],s.Zw-a[1]))
    TD*=(s.water==0)
    np.savez(name+'.npz',H=s.H.astype(np.float32),water=s.water,wl=s.wl.astype(np.float32),col=np.clip(col,0,255).astype(np.uint8),TD=TD.astype(np.float32),rid=rid.astype(np.int16),land=land,main=main,rd=rd.astype(np.float32),W=s.W,D=s.D)
    import pickle; pickle.dump(dict(plan=plan,roads=roads,info=info,route=rt,W=s.W,D=s.D),open(name+'.pkl','wb'))
if __name__=='__main__':
    m=importlib.import_module(sys.argv[1]); finish(sys.argv[1],*m.make())
