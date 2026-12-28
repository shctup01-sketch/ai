#!/usr/bin/env python3
"""What clings to a body that is burning, poisoned, cursed, bleeding, stunned, chilled or caught in a trap. Self-made, no outside pictures.
python tools/fx/status.py <dir> curse      the shreds of a curse, our own gas simulation (Gas, ball.py), about a minute -> <dir>/curse.npz
python tools/fx/status.py <dir> pack       -> rpg/fx/status.webp (1536 x 528), <dir>/look.png on the colour of grass
  y 0   : a tongue of flame, 2 kinds x 12 frames of 64 x 96, a seamless loop; it is rooted at (32, 82). The game sets several of them along the body's own outline
  y 96  : a wisp of poison, 2 x 12 of 64 x 80, about (32, 52), set the same way
  y 176 : curse, 12 of 128 x 96: 64 px a metre, the ground's middle at (64, 120), for a body about 1.5 m high and 0.8 m wide
  y 272 : a bleeding cut, 2 x 12 of 64 x 64, its middle at (32, 23)
  y 336 : stunned, 12 frames of 112 x 64: the stars going round (one sixth of a turn a loop), 80 px a metre, the middle of the circle at (56, 34)
  y 400 : frost on the ground, 256 x 128, and the shut trap in two pictures of 128 x 96 (what lies behind the foot, with the shadow, and what is in front): ground at (64, 60)"""
import sys, os, math
D, PART = sys.argv[1], sys.argv[2]; HERE = os.path.dirname(os.path.abspath(__file__)); os.makedirs(D, exist_ok=True)
sys.argv = ['ball.py']; exec(open(os.path.join(HERE, 'ball.py'), encoding='utf-8').read().split('\ndef fly():')[0].replace('os.path.abspath(__file__)', repr(os.path.join(HERE, 'ball.py'))))
N, SEAM = 12, 6; W, H, PX = 128, 160, 64; WM, HM, FOOT = W / PX, H / PX, 16 / PX

def field(seed):
    n = (96, 120, 64); dx = WM / 96; G = Gas(n, dx, seed); X, Y, Z = (G.I[0] + .5) * dx - WM / 2, (G.I[1] + .5) * dx - FOOT, (G.I[2] + .5) * dx - 64 * dx / 2; r = np.hypot(X, Z * 1.15); a = np.arctan2(Z, X)
    w = .37 * np.sqrt(np.clip(1 - ((Y - .62) / .98) ** 2, 0, 1)); return G, X, Y, Z, r, a, w                                     # w: how wide the body stands at each height
def loop(fr): return [seam(fr[N + i], fr[i], (i + 1) / (SEAM + 1)) if i < SEAM else fr[i] for i in range(N)]
edge = lambda X, Y: np.clip((WM / 2 - .02 - np.abs(X)) / .16, 0, 1) * np.clip((HM - FOOT - .04 - Y) / .22, 0, 1)

def fumes(G, lo, hi, gain, up=2.4):                                                                                             # smoke lit from above, nearest slice first; colours lo in its shade, hi where the light falls
    s = np.clip(G.S, 0, 3)[:, :, ::-1]; ab = np.cumsum(s[:, ::-1], 1)[:, ::-1] * G.dx; d = s * G.dx * gain; tr = np.exp(-np.cumsum(d, 2)); lit = np.exp(-ab * up); c = ((d * tr)[..., None] * (np.array(lo) + (np.array(hi) - np.array(lo)) * lit[..., None])).sum(2); return np.dstack([c, 1 - tr[:, :, -1]]).transpose(1, 0, 2)[::-1]

def curse():
    """black-violet shreds that wind round the chest and the head and hang down from them"""
    G, X, Y, Z, r, a, w = field(13); dt = 1 / 40; fr = []; ring = lambda y0, R, ph, t: np.exp(-((r - R) / .05) ** 2) * np.exp(-((Y - y0 - .11 * np.sin(a * 2 + ph)) / .045) ** 2) * np.clip(-.1 + 1.1 * np.sin(a * 1 - t * 2 * math.pi / (N * 3 * dt) + ph), 0, 1)
    for f in range(20 + N + SEAM):
        for q in range(3):
            t = (f * 3 + q) * dt; G.adv(dt); k = int(t * .5 / G.dx); src = ring(1.50, .36, 0, t) + ring(1.10, .46, 2.1, t) + ring(.70, .44, 4.2, t); G.S = np.maximum(G.S, src * 1.7); m = np.clip(G.S, 0, 1); G.U += dt * m * (4 * np.roll(G.W[0], -k, 2) + 7 * np.roll(G.W[1], k, 2))
            sp = 3.4 * np.exp(-((r - .45) / .22) ** 2); g = dt * 9 * np.clip(m + .25, 0, 1); G.U[0] += g * (-Z / (r + .05) * sp - G.U[0]) * .6; G.U[2] += g * (X / (r + .05) * sp - G.U[2]) * .6; G.U[1] -= dt * 1.3 * m
            G.swirl(dt, .5); G.U *= 1 - dt * .8; G.S *= 1 - dt * (2.4 + 8 * np.clip(r - .62, 0, .4)); G.project(); G.S *= edge(X, Y)
        if f >= 20: fr.append(fumes(G, (.05, .0, .11), (.74, .30, 1.0), 7, 7))
        print('curse', f, float(G.S.max()), float(np.abs(G.U).max()), flush=True)
    return loop(fr)

if PART != 'pack': np.savez_compressed(f'{D}/{PART}.npz', A=np.array(curse(), np.float32)); sys.exit()

OUT = os.path.join(HERE, '../../rpg/fx/status.webp'); SS = 3
def over(u, v): return v + u * (1 - v[..., 3:])
def size(a, w, h): return np.clip(np.dstack([np.asarray(Image.fromarray(a[..., k].astype(np.float32), 'F').resize((w, h), Image.LANCZOS)) for k in range(4)]), 0, 1)
def bloom(a, s, g): b = np.dstack([gf(a[..., k], s) for k in range(3)]) * g; o = a.copy(); o[..., :3] = 1 - (1 - a[..., :3]) * (1 - np.clip(b, 0, 1)); o[..., 3] = np.maximum(a[..., 3], np.clip(b.max(-1), 0, 1)); return o
def grid(w, h, s=SS): return np.mgrid[0:h * s, 0:w * s][::-1] / s + .5 / s
def flat(c, m): return np.dstack([np.clip(c, 0, 1) * m[..., None], m])                                                            # colour multiplied by its cover
def rim(a, e=6): h, w = a.shape[:2]; u = np.minimum(np.arange(w) + .5, w - .5 - np.arange(w)) / e; v = np.minimum(np.arange(h) + .5, h - .5 - np.arange(h)) / e; return a * (np.clip(u, 0, 1)[None, :] * np.clip(v, 0, 1)[:, None])[..., None]
def put(S, a, x, y): h, w = a.shape[:2]; k = np.maximum(a[..., 3:], 1e-3); S.paste(Image.fromarray((np.clip(np.dstack([a[..., :3] / k, a[..., 3]]), 0, 1) * 255).astype(np.uint8), 'RGBA'), (x, y))
yy, xx = np.mgrid[0:H, 0:W] + .5; core = np.exp(-(((xx - 64) / 17) ** 4 + ((yy - 98) / 34) ** 4))                                 # over the body itself everything is thinner, so that it still can be made out

def tile(h,w,s,seed,oct=3,an=1.0):                       # noise that repeats both ways, about 0, spread 1
    r=np.random.RandomState(seed); o=np.zeros((h,w))
    for i in range(oct): q=gf(r.normal(size=(h,w)),(s/2**i*an,s/2**i),mode='wrap'); o+=q/q.std()*.55**i
    return o/o.std()
def at(T,y,x): return map_coordinates(T,[y%T.shape[0],x%T.shape[1]],order=1,mode='grid-wrap')
def ramp(t,P): t=np.clip(t,0,1); X=[p[0] for p in P]; return np.dstack([np.interp(t,X,[p[1][k] for p in P]) for k in range(3)])
def flames(seed,W=64,H=96):
    w,h=W* SS,H* SS; Y,X=np.mgrid[0:h,0:w].astype(float); A=tile(h,w,h*.085,seed,3,1.5); B=tile(h,w,h*.045,seed+1,3,1.7); S=tile(h,w,h*.16,seed+2,1); v=(h*.86-Y)/(h*.80); fr=[]
    for f in range(N):
        p=f/N; sway=at(S,Y+p*h,X*0+w*.3)*w*.085*np.clip(v,0,1)**1.1; x=(X-w/2-sway)/(w*.36); a=at(A,Y+p*h,X); b=at(B,Y+2*p*h,X)
        up=np.clip(v,0,1); hw=1.0*np.clip(1-up,0,1)**.75*(.55+.45*np.clip(1-np.abs(v-.12)*1.2,0,1))+.02
        d=np.abs(x)/hw; q=1.0-d**1.5*.95-up*.62+(.34*a+.20*b)*(.45+1.1*up); q-=np.clip(-v/.15,0,1)**2*(.9+.8*x*x); fd=np.clip((v+.13)/.30,0,1); fd=fd*fd*(3-2*fd); q*=np.clip((1-np.abs(X/w*2-1))/.14,0,1)*np.clip(Y/(h*.08),0,1)
        t=np.clip(q-.10,0,1); c=ramp(t,[(0,(.55,.05,.0)),(.16,(.93,.20,.02)),(.36,(1,.46,.06)),(.60,(1,.74,.22)),(.9,(1,.93,.62))]); al=np.clip(t/.22,0,1)**1.2*(.62+.38*np.clip(t*1.6,0,1))*(.25+.75*fd)
        fr.append(size(np.dstack([c*al[...,None],al]),W,H))
    return fr
def vapour(seed,W=64,H=80):
    """wisps that well up, roll and thin away before they are high; lit from the upper left"""
    w,h=W* SS,H* SS; Y,X=np.mgrid[0:h,0:w].astype(float); r=np.random.RandomState(seed); A=tile(h,w,h*.075,seed,3); B=tile(h,w,h*.055,seed+5,2); fr=[]; P=[(r.uniform(.32,.68),r.uniform(.62,.80),r.uniform(.12,.18),(i*.618)%1,r.uniform(-.10,.10)) for i in range(7)]
    for f in range(N):
        d=np.zeros((h,w)); wx=at(A,Y+f/N*h,X)*w*.045; wy=at(A,Y+f/N*h+h*.4,X+w*.5)*w*.04
        for x0,y0,R,ph,dr in P:
            p=(f/N+ph)%1; R1=R*w*(.75+.9*p); cx=w*(x0+dr*p); cy=h*(y0-.42*p); d+=np.exp(-(((X+wx-cx)/R1)**2+((Y+wy-cy)/(R1*.9))**2)*1.1)*math.sin(math.pi*min(1,p*1.0))**.8*.62*(1-.35*p)
        d*=np.clip(1+.24*at(B,Y+f/N*h,X),.2,1.8); d*=np.clip((1-np.abs(X/w*2-1))/.2,0,1)*np.clip(Y/(h*.15),0,1)*np.clip((h-Y)/(h*.08),0,1); gy,gx=np.gradient(gf(d,4.2)); lit=np.clip(.5+(gx*.6+gy)*13,0,1)
        al=1-np.exp(-d*2.0); c=ramp(lit,[(0,(.05,.22,.02)),(.5,(.28,.62,.08)),(1,(.72,1,.30))]); fr.append(size(np.dstack([c*al[...,None],al]),W,H))
    return fr

one=lambda s:np.ones(s+(1,))
def wound(seed,W=64,H=64):
    """a short torn cut: ragged lips, dark inside, blood smeared round it and running down in threads that let go a drop now and then"""
    s=4; w,h=W*s,H*s; Y,X=np.mgrid[0:h,0:w]/s; r=np.random.RandomState(seed); n1=tile(h,w,9*s/2,seed,3); n2=tile(h,w,3.2*s/2,seed+1,3); fr=[]; an=r.uniform(.25,.75)*(1 if seed%2 else -1); L=r.uniform(10,12); cx,cy=32,23
    X1=X-cx+n1*.7; Y1=Y-cy+n1*.9; u=(X1*math.cos(an)+Y1*math.sin(an))/L; v=-X1*math.sin(an)+Y1*math.cos(an)+2.2*u*u; wd=np.clip(1-np.abs(u)**2.2,0,1)**.8*(2.5+.9*n2*.5); gash=np.clip((wd-np.abs(v))*1.1+.2,0,1)*(np.abs(u)<1.05)
    sm=np.exp(-((u/1.25)**2+((v-2.5)/6.5)**2)**1.3)*1.25+n1*.17+n2*.12-.42; smear=np.clip(sm*2.2,0,1)**1.1; sx=smear*np.clip(1.1-np.hypot((X-32)/24,(Y-26)/20)**3,0,1)
    base=np.zeros((h,w,4)); base=over(base,flat(np.array([.40,.015,.02])+np.clip(n2,-1,1)[...,None]*np.array([.07,.0,.0]),sx*.80))
    T=[]
    for i in range(3): T.append((cx+(-.55+.55*i+r.uniform(-.12,.12))*L*math.cos(an),cy+(-.55+.55*i)*L*math.sin(an)+1.5,r.uniform(12,21),r.uniform(1.0,1.5),(i*.38+.1)%1))
    for x0,y0,l,R,ph in T:                                                                        # the threads already there
        x=x0+np.sin(Y*.35+x0)*.7+n1*.35; k=np.clip((Y-y0)/l,0,1); m=np.clip((R*(1-.45*k)-np.abs(X-x))*1.3,0,1)*(Y>y0-1)*np.clip((y0+l-Y)/3,0,1); base=over(base,flat(np.array([.43,.012,.02])*one(X.shape),m*.88))
    k=np.clip(np.abs(v)/np.maximum(wd,.1),0,1); c=np.array([.17,.0,.01])+(k**2)[...,None]*np.array([.50,.05,.04]); base=over(base,flat(c,gash)); gl=np.exp(-((v+wd*.35)/.45)**2)*np.clip(n2*.7+.1,0,1)*np.clip(1-u*u,0,1); base=over(base,flat(np.array([.95,.55,.50])*one(X.shape),np.clip(gl,0,1)*.6))
    for f in range(N):
        o=base.copy()
        for x0,y0,l,R,ph in T:
            p=(f/N+ph)%1
            if p<.62: q=p/.62; y=y0+l*q**1.4; a=min(1,q*4)
            else: q=(p-.62)/.38; y=y0+l+2+(60-y0-l)*q*q; a=1-q**3
            x=x0+math.sin(y*.35+x0)*.7*(p<.62); d=np.hypot((X-x)*np.clip(1+np.clip((y-Y)/4,0,1)*1.3,1,2.4),(Y-y)/1.35); m=np.clip((R+.55-d)*1.4,0,1)*a; o=over(o,flat(np.array([.55,.015,.025])*one(X.shape)+np.exp(-((X-x+.5)**2+(Y-y+.7)**2)/.35)[...,None]*np.array([.4,.5,.5]),m))
        fr.append(size(o,W,H))
    return fr
def frost(W=256,H=128):
    """hoarfrost that has crept out over the ground: dense in the middle, feathers of ice thinning away without an edge"""
    s=3; w,h=W*s,H*s; Y,X=np.mgrid[0:h,0:w]/s; x=(X-W/2)/(W/2-4); y=(Y-H/2)/(H/2-4); a=np.arctan2(y,x); r0=np.hypot(x,y); n=tile(h,w,17*s/2,3,4); n2=tile(h,w,5*s/2,8,3); n3=tile(h,w,2.2*s/2,12,2)
    rag=r0+n*.095+n2*.03; d=np.clip(1-rag,0,1)**.85; rid=lambda q:np.clip(1-np.abs(q)*2.6,0,1)**2
    wx=n*5; vein=np.zeros((h,w)); r=np.random.RandomState(5)
    for i in range(46):                                                                            # feathers: a stem running outward with short barbs
        th=i/46*2*math.pi+r.uniform(-.07,.07); r1=r.uniform(.05,.45); L=r.uniform(.25,.5); ct,st=math.cos(th),math.sin(th); px=(x+n2*.012)*ct+(y+n*.010)*st-r1; py=-(x+n2*.012)*st+(y+n*.010)*ct; k=np.clip(px/L,0,1); on=(px>0)*(px<L); stem=np.clip(1-np.abs(py)/(.007*(1.3-k)),0,1)
        b=np.abs(py); br=np.clip(1-np.abs(((px-b*.8)*26)%1-.5)/.20,0,1)*np.clip(1-b/(.055*(1.05-k)),0,1); vein=np.maximum(vein,on*np.maximum(stem,br*.62)*(1-k)**.5)
    al=np.clip(d*1.25,0,1)*(.60+.10*n2)+vein*np.clip(d*2.4,0,1)*.26; al=np.clip(al,0,.86)*np.clip((1-r0)/.12,0,1); al*=np.clip(1+.15*n3,.6,1.2); br=np.clip(.52+.16*n2+.12*n3+vein*.36+.15*(1-r0),0,1); c=np.array([.50,.68,.86])+br[...,None]*np.array([.46,.30,.14]); sp_=np.clip(n3*n2-3.4,0,1)*d; c=c+sp_[...,None]; return size(np.dstack([np.clip(c,0,1)*al[...,None],al]),W,H)
def trap(W=128,H=96,sp=.479,cp=.878):
    """the ranger's iron trap, shut round an ankle, lying on the ground as the game looks at it. Two pictures: what lies behind the foot, with the shadow, and what is in front of it"""
    s=4; w,h=W*s,H*s; M=52*s; CX,CY=w/2,h*.62; r=np.random.RandomState(2); P=[];NN=[];K=[]
    def add(p,n,k): P.append(p.reshape(-1,3)); NN.append(n.reshape(-1,3)); K.append(np.full(p.reshape(-1,3).shape[0],k,float))
    yaw=.42; R=.86
    def tube(C,T,rad,k,flatn=1.0):                                                                 # a bar along the points C with directions T
        up=np.array([0,1,0.]); a=np.cross(T,up); a/=np.linalg.norm(a,axis=1,keepdims=True)+1e-9; b=np.cross(a,T); q=np.linspace(0,2*np.pi,40,endpoint=False); n=a[:,None]*np.cos(q)[None,:,None]+b[:,None]*np.sin(q)[None,:,None]; add(C[:,None]+n*rad,n,k)
    def cone(p,d,l,rad,k):
        d=d/np.linalg.norm(d); a=np.cross(d,[.3,.8,.5]); a/=np.linalg.norm(a); b=np.cross(d,a); t=np.linspace(0,1,46); q=np.linspace(0,2*np.pi,30,endpoint=False); n=a[None]*np.cos(q)[:,None]+b[None]*np.sin(q)[:,None]; add((p+d*l*t[:,None])[:,None]+n[None]*rad*(1-t)[:,None,None],np.broadcast_to((n+d*.35)[None],(46,30,3)),k)
    for sd in (1,-1):                                                                              # the jaws: half rings hinged on the x axis, stood up towards each other
        t=np.linspace(0,np.pi,520); flatp=np.stack([np.cos(t)*R,0*t,np.sin(t)*R*.80],1); tilt=.15 if sd>0 else .80; ca,sa=math.cos(tilt),math.sin(tilt); rot=lambda q:np.stack([q[...,0],q[...,2]*sa+.05,sd*q[...,2]*ca],-1); C=rot(flatp); T=np.gradient(C,axis=0); T/=np.linalg.norm(T,axis=1,keepdims=True); tube(C,T,.052,0)
        for i in range(9):
            tt=np.pi*(i+1)/10; p=rot(np.array([math.cos(tt)*R,0,math.sin(tt)*R*.80])); inn=rot(np.array([math.cos(tt)*R*.55,0,math.sin(tt)*R*.80*.55]))-p; inn=inn/np.linalg.norm(inn)+np.array([0,.25,-sd*.75]); cone(p,inn,.23,.062,1)
    x=np.linspace(-R-.34,R+.34,700); C=np.stack([x,0*x+.035,0*x],1); T=np.tile([1.,0,0],(700,1)); tube(C,T,.05,0)                 # the bed plate and the springs at its ends
    for e in (1,-1):
        q=np.linspace(0,2*np.pi,260); C=np.stack([e*(R+.17)+np.cos(q)*.20,.09+.03*np.cos(q),np.sin(q)*.115],1); T=np.gradient(C,axis=0); T/=np.linalg.norm(T,axis=1,keepdims=True); tube(C,T,.036,0)
    p=np.concatenate(P); n=np.concatenate(NN); k=np.concatenate(K); cy,sy=math.cos(yaw),math.sin(yaw); ro=lambda q:np.stack([q[:,0]*cy+q[:,2]*sy,q[:,1],-q[:,0]*sy+q[:,2]*cy],1); p=ro(p)*.62; n=ro(n); n/=np.linalg.norm(n,axis=1,keepdims=True)
    sh=np.zeros((h,w)); gx=(CX+(p[:,0]+p[:,1]*.55)*M).astype(int); gy=(CY+(p[:,2]+p[:,1]*.18)*sp*M).astype(int); g=(gx>=0)&(gx<w)&(gy>=0)&(gy<h); sh[gy[g],gx[g]]=1; sh=np.clip(gf(sh,s*1.1)*2.2,0,1)*.62+np.clip(gf(sh,s*4)*1.6,0,1)*.30
    view=np.array([0,sp,cp]); lt=np.array([-.45,.75,.48]); lt/=np.linalg.norm(lt); hv=lt+view; hv/=np.linalg.norm(hv); dep=p[:,1]*sp+p[:,2]*cp; X=(CX+p[:,0]*M).astype(int); Y=(CY+(p[:,2]*sp-p[:,1]*cp)*M).astype(int); no=tile(h,w,5*s/2,4,3); out=[]
    face=(n@view)>-.05
    for front in (0,1):
        ok=face&((p[:,2]>=0)==bool(front))&(X>=0)&(X<w)&(Y>=0)&(Y<h); o=np.argsort(dep[ok]); xx,yy=X[ok][o],Y[ok][o]; nn=n[ok][o]; kk=k[ok][o]; df=np.clip(nn@lt,0,1); spc=np.clip(nn@hv,0,1)**22; c=(np.array([.20,.19,.195])+df[:,None]*np.array([.56,.55,.56]))*(1+.55*kk[:,None])+spc[:,None]*(.65+.35*kk[:,None]); ru=np.clip(no[yy,xx]*.5+.05,0,.55)*(1-kk*.6); c=c*(1-ru[:,None])+c*np.array([1.05,.62,.36])*ru[:,None]
        im=np.zeros((h,w,3)); m=np.zeros((h,w)); im[yy,xx]=c; m[yy,xx]=1
        for _ in range(2):                                                                         # close pin holes between the points
            f=gf(m,.8); q=(m==0)&(f>.45); im[q]=(np.dstack([gf(im[...,i]*m,.8) for i in range(3)])/np.maximum(f,1e-3)[...,None])[q]; m[q]=1
        a=flat(im,m); edge=np.clip(gf(m,s*.45)*1.9,0,1)*.75; a=over(flat(np.zeros((h,w,3))+.03,edge),a)
        if not front: a=over(flat(np.zeros((h,w,3))+np.array([.03,.03,.02]),sh),a)
        out.append(size(a,W,H))
    return out

def stars(f):                                                                                                                     # six stars on a slanted circle, the far ones small and dim, light drawn out behind each
    w, h = 112, 64; X, Y = grid(w, h); o = np.zeros((h * SS, w * SS, 4)); tilt = -.10; L = []
    for i in range(6):
        for j in range(9): L.append((i, j, (i + f / N) * math.pi / 3 - j * .062))
    for i, j, a in sorted(L, key=lambda q: (math.sin(q[2]), -q[1])):
        d = (math.sin(a) + 1) / 2; ex, ey = math.cos(a) * 41, math.sin(a) * 13; x = 56 + ex * math.cos(tilt) - ey * math.sin(tilt); y = 34 + ex * math.sin(tilt) + ey * math.cos(tilt)
        if j: R = (3.2 + 1.8 * d) * (1 - j / 10); g = np.exp(-((X - x) ** 2 + (Y - y) ** 2) / (R * R * .7)) * (.20 + .28 * d) * (1 - j / 9); o = over(o, flat(np.ones(X.shape + (1,)) * np.array([1, .72, .18]), g)); continue
        R = 5.4 + 3.6 * d; th = np.arctan2(Y - y, X - x) + f / N * math.pi / 2.5 * 2 + i; rr = np.hypot(X - x, Y - y); k = 5; q = np.abs(((th / (2 * math.pi) * k) % 1) - .5) * 2; rad = R * (.44 + .56 * q ** 1.5); m = np.clip((rad - rr) * 1.3, 0, 1); ol = np.clip((rad + 1.3 - rr) * 1.3, 0, 1); c = np.array([1.0, .74, .12]) + np.clip(1 - rr / R * 1.25, 0, 1)[..., None] * np.array([.1, .28, .75]); br = .55 + .45 * d; gl = np.exp(-(rr / (R * 1.15)) ** 2) * .55 * br
        o = over(o, flat(np.ones(X.shape + (1,)) * np.array([1, .66, .16]), gl)); o = over(o, flat(np.ones(X.shape + (1,)) * np.array([.42, .20, .02]), ol * br)); o = over(o, flat(c * br, m))
    return size(o, w, h)

def bubbles(a, f, seed):                                                                                                         # they swell in the vapour, climb and burst
    h, w = a.shape[:2]; X, Y = grid(w, h); o = np.zeros((h * SS, w * SS, 4)); r = np.random.RandomState(seed)
    for i in range(5):
        x0, y0, R, ph, sw = r.uniform(14, 50), r.uniform(48, 70), r.uniform(2.4, 4.6), (i * .618) % 1, r.uniform(-1, 1); p = (f / N + ph) % 1; q = p / .82; x = x0 + 3 * math.sin(p * 6 + i) + sw * 5 * p; y = y0 - 26 * p
        if q < 1:
            R *= max(.1, min(1, q * 2.6)) ** .7; d = np.hypot(X - x, Y - y) / R; m = np.clip((1 - d) * R * 1.2, 0, 1); lit = np.exp(-(((X - x) / R + .38) ** 2 + ((Y - y) / R + .42) ** 2) / .055); low = np.exp(-(((X - x) / R - .30) ** 2 + ((Y - y) / R - .45) ** 2) / .16); e = np.clip(d, 0, 1) ** 3
            c = np.array([.20, .52, .04]) + e[..., None] * np.array([.42, .48, .10]) + low[..., None] * np.array([.35, .42, .05]) + lit[..., None] * np.array([.9, .9, .8]); o = over(o, flat(c, m * np.clip(.30 + .6 * e + lit + .3 * low, 0, 1)))
        else:
            u = (q - 1) / .22
            for j in range(6): an = j * 1.047 + i; b = np.clip(1.5 - np.hypot(X - x - math.cos(an) * R * (1 + 1.1 * u), Y - y - math.sin(an) * R * (1 + 1.1 * u)), 0, 1) * (1 - u); o = over(o, flat(np.array([.78, 1, .35]) * np.ones(X.shape + (1,)), b))
    return over(a, size(o, w, h))

S = Image.new('RGBA', (1536, 528), (0, 0, 0, 0)); A = np.load(f'{D}/curse.npz')['A']
for v in range(2):
    F, V, B = flames((3, 21)[v]), vapour((4, 9)[v]), wound((3, 6)[v])
    for f in range(N): x = (v * N + f) * 64; put(S, rim(F[f], 3), x, 0); put(S, rim(bubbles(V[f], f, 4 + v), 3), x, 96); put(S, rim(B[f], 2), x, 272)
for f in range(N): a = size(A[f], W, H) * (1 - .30 * core)[..., None]; put(S, rim(bloom(a, 3.5, .5)[24:120]), f * W, 176); put(S, rim(stars(f), 3), f * 112, 336)
b, f = trap(); put(S, frost(), 0, 400); put(S, b, 256, 400); put(S, f, 384, 400)
S.save(OUT, quality=82, alpha_quality=86, method=6); print(S.size, os.path.getsize(OUT))
al = np.asarray(Image.open(OUT))[..., 3]; bx = []                                                                                    # AFX in index.html: where in each small cell anything is drawn (left, top, width, height), so that the empty rest is never laid down
for y0, h in ((0, 96), (96, 80), (272, 64)):
    for i in range(24): m = al[y0:y0 + h, i * 64:i * 64 + 64] > 14; ys, xs = np.where(m.any(1))[0], np.where(m.any(0))[0]; bx += [int(xs[0]), int(ys[0]), int(xs[-1] - xs[0] + 1), int(ys[-1] - ys[0] + 1)]
print('AFX', ','.join(map(str, bx)))
bg = Image.new('RGBA', S.size, (74, 84, 50, 255)); bg.alpha_composite(S); bg.convert('RGB').save(f'{D}/look.png')
