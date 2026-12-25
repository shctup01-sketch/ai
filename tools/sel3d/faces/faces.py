# the painted faces, drawn anew: python3 faces.py <id>.. -> <id>_face.png (1024, 150 mm wide) and <id>_face.json (which triangles take it, their picture places and even normals)
# the skin is the model's own picture seen from the front, cleaned; brows, eyes and lips are drawn by hand over it, in millimetres (0 = the middle of the head, 45 mm over its joint)
# FACES: folder of dump.mjs and look.py (outside this repository); looks at z.png there
import sys, os; OUT=os.environ['FACES']+'/'; os.environ['RANGER']=os.environ['FACES']; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))+'/../ranger'); import json, math, numpy as np; from PIL import Image, ImageDraw; from scipy import ndimage as ndi; from ras import load
#            c: middle; in, top, out, bot: corners and heights of the eye; i: iris x, y, radius; col: iris out to in; brow; m: mouth x, half width, line, corner y, upper, lower; lip colours and strength
F={
'archer-m':dict(n=(0, -17.5, 8.6),c=0,e=[(18.5,24.6),(30,29.2),(44.5,28.4),(31,22.6)],i=(31,26.7,5.7),ir=[(32,42,30),(98,118,86)],b=[(11.5,31.5),(22,36.6),(35,40.4),(46,39)],bw=4.4,m=(0,19.5,-32.0,-31.0,-29.0,-39.5),lu=(172,104,96),ll=(196,128,118),la=.55,man=1),
'knight-m':dict(n=(0, -45.4, 8.6),c=0,e=[(14.5,-8.6),(27,-2.9),(41.5,-4.6),(28.5,-10.3)],i=(28.3,-5.6,5.6),ir=[(34,32,42),(108,102,124)],b=[(10.5,-.6),(22,3.4),(35,8.8),(44,7.2)],bw=4.4,m=(0,19.5,-61.6,-60.2,-58.7,-68.8),lu=(176,106,100),ll=(200,132,124),la=.55,man=1),
'knight-f':dict(n=(0, -8.4, 6.4),c=.6,e=[(15.8,29.4),(31,38.2),(46,34.8),(32,25.8)],i=(31,32.9,7.3),ir=[(38,44,54),(112,126,140)],b=[(13,42.6),(22,46.6),(33,49.2),(46,46.4)],bw=3.4,m=(.5,18,-25.2,-24.0,-21.3,-33.6),lu=(196,104,98),ll=(214,126,116),la=.72,man=0),
'druid-m':dict(n=(13.4, 7.4, 9),c=12.2,e=[(13.5,43.0),(28,49.0),(41,45.6),(28,40.4)],i=(28.2,45.6,5.8),ir=[(44,42,26),(126,116,74)],b=[(9.5,50.6),(21,54.2),(35,57.4),(44,55.6)],bw=4.6,m=(11.2,18.5,-12.7,-11.8,-10.0,-18.8),lu=(160,98,86),ll=(180,118,102),la=.5,man=1),
'druid-f':dict(n=(0, -8.6, 6.8),c=.2,e=[(13,24.0),(26,29.9),(41,26.2),(27,19.8)],i=(26,25.9,6.4),ir=[(46,46,28),(130,126,82)],b=[(11,36.4),(21,40.0),(31,41.6),(43,38.6)],bw=3.4,m=(1,17.5,-25.9,-25.4,-21.8,-35.4),lu=(192,98,96),ll=(214,122,118),la=.75,man=0),
'mage-m':dict(n=(0, -20.6, 8.4),c=.4,e=[(14.3,17.4),(28.5,24.2),(45,21.6),(29,16.2)],i=(28.6,20.9,5.9),ir=[(40,34,34),(112,96,90)],b=[(9,23.4),(20,28.8),(33,32.0),(45,30.4)],bw=4.2,m=(0,19.5,-37.4,-36.6,-34.6,-43.8),lu=(176,112,100),ll=(196,134,118),la=.5,man=1),
'mage-f':dict(n=(-0.4, 9.8, 5.5),c=-.6,e=[(15.6,45.2),(30,52.8),(45,49.8),(29.5,41.0)],i=(29.3,47.9,7.6),ir=[(52,30,46),(140,98,124)],b=[(14.5,59.6),(24,62.8),(36,63.6),(47,60.2)],bw=3.0,m=(-.3,16,-6.0,-5.4,-1.6,-14.8),lu=(188,52,66),ll=(218,92,100),la=.85,man=0)}
EY=3.4; N=2048; W=150.; K=N/W; yy,xx=np.mgrid[0:N,0:N]; X=(xx+.5)/K-W/2; Y=W/2-(yy+.5)/K; px=lambda p:[((x+W/2)*K,(W/2-y)*K) for x,y in p]
g=lambda a,s:ndi.gaussian_filter(a,s*K); bl=lambda x,y,rx,ry:np.exp(-((X-x)/rx)**2-((Y-y)/ry)**2)
def poly(p,soft=.12): i=Image.new('L',(N,N)); ImageDraw.Draw(i).polygon(px(p),fill=255); return g(np.asarray(i)/255.,soft)
def stroke(p,w,soft=.1):
    i=Image.new('L',(N,N)); d=ImageDraw.Draw(i); q=px(p); n=len(q); w=np.interp(np.linspace(0,1,n),np.linspace(0,1,len(w)),w)
    for k in range(n-1):
        for t in np.linspace(0,1,14): r=max(.35,(w[k]+(w[k+1]-w[k])*t)*K/2); x=q[k][0]+(q[k+1][0]-q[k][0])*t; y=q[k][1]+(q[k+1][1]-q[k][1])*t; d.ellipse([x-r,y-r,x+r,y+r],fill=255)
    return g(np.asarray(i)/255.,soft)
def curve(P,n=40):
    P=[np.array(p,float) for p in P]; P=[2*P[0]-P[1]]+P+[2*P[-1]-P[-2]]; o=[]
    for k in range(1,len(P)-2):
        for t in np.linspace(0,1,n//(len(P)-3)+2)[:-1]: a,b,c,d=P[k-1:k+3]; o.append(.5*((2*b)+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3))
    return o+[P[-2]]
def fill(im,m,ss=(1.,2.5,6.,14.)):   # what is not m is drawn in from round about, near first; im at 1000
    k=1000/W; o=np.zeros_like(im); w=np.zeros(im.shape[:2])
    for s in ss: a=ndi.gaussian_filter(m*1.,s*k); v=np.dstack([ndi.gaussian_filter(im[...,q]*m,s*k) for q in range(3)])/np.maximum(a,1e-4)[...,None]; t=np.clip(a/.25,0,1)*(1-w); o+=v*t[...,None]; w+=t
    return o/np.maximum(w,1e-4)[...,None]
def paint(id):
    f=F[id]; z=np.load(OUT+id+'.npz'); c=z['c']; r,gg,b=c[...,0],c[...,1],c[...,2]; rng=np.random.default_rng(5); yl,xl=np.mgrid[0:1000,0:1000]; x1=(xl+.5)*W/1000-W/2; y1=W/2-(yl+.5)*W/1000
    lum=.3*r+.59*gg+.11*b; skin=(lum>148)&(r-b>10)&(r-b<95)&(z['t']>=0)
    if id.startswith('druid'): skin|=(gg>b+22)&(gg>r-34)&(lum>70)&(y1<f['e'][3][1]-4)&(np.abs(x1-f['c'])<52)&(np.abs(x1-f['c'])>12)   # the green war paint on the cheeks
    ey=np.zeros(skin.shape,bool)
    for s in (1,-1):
        xs=(x1-f['c'])*s; e=f['e']; ey|=(xs>e[0][0]-4)&(xs<e[2][0]+4)&(y1>e[3][1]-3.2)&(y1<e[1][1]+3.5); yb=np.interp(xs,[p[0] for p in f['b']],[p[1] for p in f['b']]); ey|=(xs>f['b'][0][0]-3)&(xs<f['b'][3][0]+3)&(np.abs(y1-yb)<4.6)
    m=f['m']; lp=(np.abs(x1-m[0])<m[1]+3)&(y1<m[4]+1.8)&(y1>m[5]-1.8)
    ok=ndi.binary_erosion(skin,iterations=4)&~ey&~lp; far=fill(c,ok); near=np.dstack([ndi.gaussian_filter(c[...,q],1.0*1000/W) for q in range(3)]); k=ndi.gaussian_filter(ndi.binary_erosion(ok,iterations=6)*1.,5)[...,None]; base=far*(1-k)+fill(c,ok,(1.1,2.5,6.,14.))*k
    C=np.asarray(Image.fromarray(base.clip(0,255).astype('uint8')).resize((N,N),Image.BICUBIC),float).copy()
    C=np.dstack([ndi.gaussian_filter(C[...,q],2) for q in range(3)])*(1+(g(rng.standard_normal((N,N)),.5)*K*.5*.012)[...,None])
    def on(k,col,a=1.): C[:]=C*(1-(k*a)[...,None])+np.array(col,float)*(k*a)[...,None]
    def tint(k,q): C[:]=C*(1+k[...,None]*(np.array(q)-1))
    man=f['man']; cx=f['c']
    # nose: wings and nostrils; then the lips
    nx,ny,nw=f['n']; q=.62 if not man else .72; on(sum(stroke(curve([(nx+s*nw*.46,ny+.2),(nx+s*nw*.72,ny+1.1),(nx+s*nw*.9,ny)]),[.6,1.4,.5],.3) for s in(1,-1)),[112,58,52],q); tint(bl(nx,ny-1.4,nw*1.05,1.9),[.92,.82,.8]); on(sum(stroke(curve([(nx+s*nw*1.02,ny+.4),(nx+s*nw*1.18,ny+3.2),(nx+s*nw*1.08,ny+6.4)]),[.4,.8,.2],.5) for s in(1,-1)),[172,108,100],.5 if man else .12); tint(sum(bl(nx+s*nw*.98,ny+9,2.4,8) for s in(1,-1)),[.95,.89,.87]); tint(bl(nx,ny+12,2.6,13),[1.025,1.03,1.03])
    mx,hw,ln,co,up,lo=m; P=lambda t,y:(mx+t*hw,y); h=up-ln; cu=curve([P(-1,co),P(-.62,ln+h*.62),P(-.23,up),P(0,up-h*.32),P(.23,up),P(.62,ln+h*.62),P(1,co)]); md=curve([P(1,co),P(.62,ln+.1),P(.26,ln+.45),P(0,ln-.35),P(-.26,ln+.45),P(-.62,ln+.1),P(-1,co)]); lw=curve([P(1,co),P(.62,ln+(lo-ln)*.6),P(.27,lo+.2),P(0,lo),P(-.27,lo+.2),P(-.62,ln+(lo-ln)*.6),P(-1,co)])
    s0=.55 if man else .35; on(poly(cu+md,s0),f['lu'],f['la']); L=poly(md[::-1]+lw,s0+.15); on(L,f['ll'],f['la']); tint(poly(md[::-1]+lw,.4)*np.clip((lo+3-Y)/3,0,1),[.93,.87,.87]); on(bl(mx-.8,(ln+lo)/2-.2,hw*.36,1.2),[252,212,204],.22 if man else .5); on(stroke(md,[.35]+[.75]*(len(md)-2)+[.35],.16),[104,44,42],.8); on(sum(bl(mx+q*hw*1.01,co,1.3,1.) for q in(1,-1)),[140,80,72],.42); tint(bl(mx,lo-2.4,hw*.45,1.5),[.93,.87,.85])
    for s in (1,-1):
        T=lambda P:[(cx+s*x,y) for x,y in P]; (ax,ay),(tx,ty),(ox,oy),(bx,by)=f['e']; wd=ox-ax; ht=ty-by; sx=lambda q:cx+s*q
        dk=1.05; e1,e2=([.80,.735,.72],[.78,.70,.69]) if man else ([.84,.70,.69],[.82,.67,.66]); tint(bl(sx((ax+ox)/2),ty+1.6,wd*.56,3.8),1-dk*(1-np.array(e1))); tint(bl(sx(ox),oy-.4,5.6,4.0),1-dk*(1-np.array(e2))); tint(bl(sx((ax+ox)/2+1),by-1.6,wd*.42,2.1),[.93,.84,.83]); tint(bl(sx(ax-1.2),ay+2,3.4,4.6),[.92,.83,.81])
        top=curve(T([(ax,ay),(ax+(tx-ax)*.45,ay+(ty-ay)*.74),(tx,ty),(tx+(ox-tx)*.55,oy+(ty-oy)*.72),(ox,oy)])); bot=curve(T([(ox,oy),(bx+(ox-bx)*.55,by+(oy-by)*.38),(bx,by),(ax+(bx-ax)*.45,by+(ay-by)*.36),(ax,ay)])); E=poly(top+bot,.1)
        on(E,[212,199,194]); ly=np.interp(X,*zip(*sorted((p[0],p[1]) for p in top))); tint(E*np.clip(1-(ly-Y)/(ht*.42),0,1),[.46,.4,.42]); tint(E*np.clip((np.abs(X-sx(f['i'][0]))-wd*.3)/(wd*.22),0,1),[.86,.74,.72])
        ix,iy,R=sx(f['i'][0]),f['i'][1],f['i'][2]; r=np.hypot(X-ix,Y-iy); an=np.arctan2(Y-iy,X-ix); I=g((r<R)*1.,.12)*E; fib=.5+.5*np.interp((an+np.pi)/(2*np.pi)*180,np.arange(181),rng.random(181)); d0,d1=[np.array(q,float) for q in f['ir']]; ic=np.stack([np.interp(r/R,[0,.38,.62,.86,1],[d1[q]*1.12,d1[q]*1.1,d1[q]*.84,d0[q]*1.1,d0[q]*.5]) for q in range(3)],2)*(.62+.5*fib)[...,None]*(1.26-.8*np.clip((Y-iy+R*.5)/(R*1.3),0,1))[...,None]
        C[:]=C*(1-I[...,None])+ic*I[...,None]; on(g((r<R*.37)*1.,.12)*E,[13,11,12]); on(g((np.hypot(X-ix+R*.33,Y-iy-R*.3)<R*.2)*1.,.13)*E,[255,253,248],.95); on(g((np.hypot(X-ix-R*.36,Y-iy+R*.4)<R*.11)*1.,.2)*E,[222,222,214],.45); on(bl(sx(ax+1.3),ay+.3,1.3,.9)*E,[206,134,128],.75)
        on(stroke(curve(T([(ax+2,ay+4.4),(tx-4,ty+2.4),(tx+3,ty+3.0),(ox-3.5,oy+3.6),(ox+1.5,oy+1.6)])),[.2]+[.7]*41+[.25],.3),[108,62,56],.5 if not man else .42)
        n=len(top); on(stroke(top+[np.array(p) for p in T([(ox+1.5,oy+.5),(ox+2.8,oy+1.3)])] if not man else top,list(np.interp(np.linspace(0,1,n),[0,.2,.6,1],[.4,.95,1.6,1.7] if not man else [.5,1.15,1.7,1.5]))+([.9,.15] if not man else []),.12),[36,22,21],.96)
        for t in np.linspace(.22,1,17 if not man else 11): p=top[int(t*(n-1))]; l=(1.2+2.2*t)*(1 if not man else .5); a=math.radians(100-62*t); on(stroke([(p[0],p[1]),(p[0]+s*l*.55*math.cos(a+.25),p[1]+l*.5*math.sin(a+.25)),(p[0]+s*l*math.cos(a),p[1]+l*math.sin(a))],[.5,.3,.06],.07),[34,22,21],.82)
        on(stroke(bot,[.45]+[.34]*(len(bot)-2)+[.15],.18),[104,58,54],.66)
        B=curve(T(f['b'])); w=f['bw']; on(stroke(B,list(np.interp(np.linspace(0,1,len(B)),[0,.12,.5,1],[w*.55,w,w*.92,.5])),.6),[58,42,37],.8)
        for t in np.linspace(0,.97,80): p=B[int(t*(len(B)-1))]; h=np.interp(t,[0,.12,.5,1],[w*.5,w*.74,w*.66,.4]); o=(rng.random()-.58)*h; a=math.radians(np.interp(t,[0,.3,1],[72,34,-14])+rng.normal()*8); l=2.4*(1-.35*t); on(stroke([(p[0],p[1]+o),(p[0]+s*l*math.cos(a),p[1]+o+l*math.sin(a))],[.36,.08],.06),[50,35,31],.62)
    im=Image.fromarray(C.clip(0,255).astype('uint8')).resize((1024,1024),Image.LANCZOS); im.save(OUT+id+'_face.png'); return ndi.gaussian_filter(skin*1.,3),ey|lp
def assign(id,skin,feat):
    f=F[id]; z=np.load(OUT+id+'.npz'); t=z['t']; D=z['z']*1000; cy=float(z['cy']); m=load(id); P=m['P'].reshape(-1,3); I=m['I'].reshape(-1,3); H=m['H']; kk=np.where(H[I].mean(1)>.4)[0]; t=np.where(t>=0,kk[np.maximum(t,0)],-1); NN=m['N'].reshape(-1,3) if 'N' in m else None; yl,xl=np.mgrid[0:1000,0:1000]; x1=(xl+.5)*W/1000-W/2-f['c']; y1=W/2-(yl+.5)*W/1000
    # the bare face as a surface: hair stands out from it
    s=(skin>.6)&(t>=0)&~feat; w=s*1.; G=np.zeros_like(D); q=np.zeros_like(D)
    for r in (8,20,60): a=ndi.gaussian_filter(w,r); v=ndi.gaussian_filter(np.where(s,D,0),r)/np.maximum(a,1e-5); u=np.clip(a/.2,0,1)*(1-q); G+=v*u; q+=u
    G/=np.maximum(q,1e-5); e=f['e']; v=t>=0; n=np.bincount(t[v],minlength=len(I)); ms=lambda a:np.bincount(t[v],a[v],minlength=len(I))/np.maximum(n,1); sk=ms(skin); ft=ms(feat*1.); up=ms(D-G); cx=ms(x1); yy=ms(y1)
    A=P[I]; fn=np.cross(A[:,1]-A[:,0],A[:,2]-A[:,0]); ar=np.linalg.norm(fn,axis=1); fn/=np.maximum(ar,1e-12)[:,None]; full=ar*.5*np.abs(fn[:,2])*1e6*(1000/W)**2; vis=n/np.maximum(full,1e-3)
    top=max(p[1] for p in f['b'])+32; T=(H[I].mean(1)>.4)&(n>0)&(fn[:,2]>.12)&(vis>.25)&(np.abs(up)<2.6)&((sk>.55)|(ft>.5))&(np.abs(cx)<50)&(yy<top)&(yy>f['m'][5]-16)
    lipz=ms(((np.abs(x1+f['c']-f['m'][0])<f['m'][1]+2)&(y1<f['m'][4]+2)&(y1>f['m'][5]-2))*1.); eyez=np.where(lipz>.02,0,ft); fc=(H[I].mean(1)>.4)&(n>0)&(fn[:,2]>.05)&(vis>.08); T|=fc&(lipz>.02)&(np.abs(up)<9)|fc&(eyez>.02)&(up>-14)&np.where(yy<e[1][1]+2.5,(up<4.8)&(np.abs(cx)<e[2][0]+3),(up<EY)&(sk>.35)|(up<.9)&(np.abs(cx)<f['b'][3][0]-3)&(yy<f['b'][2][1]+3)); print(id,'eye tris left out',(fc&(eyez>.3)&~T).sum(),np.sort(up[fc&(eyez>.3)&~T]).round(1)[:12])
    # normals: evened over the face by place
    k=np.round(P*2e4).astype(np.int64); _,pl=np.unique(k,axis=0,return_inverse=True); pl=pl.ravel(); M=pl.max()+1; J=pl[I]; Q=(H[I].mean(1)>.4)&(fn[:,2]>-.1); nr=np.zeros((M,3)); 
    for _ in range(3):   # small pieces left over inside the painted face go with it
        pt=np.zeros(M,bool); pt[J[T].ravel()]=True; cq=P[I].mean(1)*1000; T|=(H[I].mean(1)>.4)&pt[J].all(1)&(fn[:,2]>-.35)&(ar*5e5<60)&(np.abs(cq[:,0]-f['c'])<46)&(cq[:,1]-cy*1000<top)&(np.abs(np.where(n>0,up,0))<6)

    for j in range(3): np.add.at(nr,J[Q][:,j],fn[Q]*ar[Q][:,None])
    nr/=np.maximum(np.linalg.norm(nr,axis=1,keepdims=True),1e-12)
    for _ in range(3):
        o=nr*1.2
        for a_,b_ in ((0,1),(1,2),(2,0)): np.add.at(o,J[T][:,a_],nr[J[T][:,b_]]*.5); np.add.at(o,J[T][:,b_],nr[J[T][:,a_]]*.5)
        nr=o/np.maximum(np.linalg.norm(o,axis=1,keepdims=True),1e-12)
    vi=np.unique(I[T]); uv=np.stack([(P[vi,0]*1000+W/2)/W,(W/2-(P[vi,1]-cy)*1000)/W],1); json.dump(dict(tri=np.where(T)[0].tolist(),T=np.searchsorted(vi,I[T]).ravel().tolist(),p=P[vi].astype(float).round(9).ravel().tolist(),uv=uv.round(5).ravel().tolist(),n=nr[pl[vi]].round(4).ravel().tolist()),open(OUT+id+'_face.json','w'))
    pic=np.asarray(Image.open(OUT+id+'_face.png').resize((1000,1000)),float); o=z['c'].copy(); mk=np.isin(t,np.where(T)[0]); o[mk]=pic[mk]; print(id,'triangles',T.sum()); return np.hstack([z['c'],pic,o])
def one(id): s,ft=paint(id); return assign(id,s,ft)
if __name__=='__main__':
    from multiprocessing import Pool; L=sys.argv[1:] or list(F); R=Pool(4).map(one,L); o=Image.new('RGB',(2*1110,370*((len(L)+1)//2)))
    for i,r in enumerate(R): o.paste(Image.fromarray(r.clip(0,255).astype('uint8')).resize((1110,370),Image.LANCZOS),(i%2*1110,i//2*370))
    o.save(OUT+'z.png')
