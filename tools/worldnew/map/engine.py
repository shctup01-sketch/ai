# World-plan engine: authored curves (coast, ridges, rivers) -> height, water, regions grown over the land, roads by least effort.
# x right, z down the screen (metres). Nothing here is laid on a grid of cells: borders come out of ridges and rivers.
import numpy as np, sys
from scipy import ndimage as ndi
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra
from scipy.interpolate import RBFInterpolator, splprep, splev
from scipy.spatial import cKDTree
import os; sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../world'))
from wcore import fbm, ridged
C=4.0
def ss(a,b,x): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
def curve(P,closed=False,step=6.0):
    """smooth curve through control points; extra columns (width, height..) are interpolated with it"""
    P=np.array(P,float)
    if closed: P=np.vstack([P,P[:1]])
    if len(P)==2: t=np.linspace(0,1,max(2,int(np.hypot(*(P[1,:2]-P[0,:2]))/step)))[:,None]; return P[0]*(1-t)+P[1]*t
    d=np.r_[0,np.cumsum(np.hypot(*np.diff(P[:,:2],axis=0).T))]; k=min(3,len(P)-1); n=max(8,int(d[-1]/step)); u=np.linspace(0,1,n)
    tck,_=splprep([P[:,0],P[:,1]],u=d/d[-1],s=0,k=k,per=closed); xy=np.array(splev(u,tck)).T
    ex=[np.interp(u,d/d[-1],P[:,c]) for c in range(2,P.shape[1])]
    return np.c_[xy,np.array(ex).T] if ex else xy
class World:
    def __init__(s,W,D,seed=1):
        s.W,s.D,s.seed=W,D,seed; s.hk=1.0; s.nx,s.nz=int(W/C),int(D/C); s.X,s.Z=np.meshgrid((np.arange(s.nx)+.5)*C,(np.arange(s.nz)+.5)*C)
        # every authored line is read through this warp, so no line stays as straight as it was drawn
        w=lambda k,f,a:(fbm(s.X/f,s.Z/f,4,seed+k)-.5)*2*a
        s.Xw=s.X+w(1,260,70)+w(3,70,18); s.Zw=s.Z+w(2,260,70)+w(4,70,18); s.P=np.c_[s.Xw.ravel(),s.Zw.ravel()]
        s.H=np.zeros_like(s.X); s.water=np.zeros(s.X.shape,np.uint8); s.wl=np.full(s.X.shape,-99.); s.ridge=np.zeros_like(s.X)
    def dist(s,cv):
        d,i=cKDTree(cv[:,:2]).query(s.P,workers=-1); return d.reshape(s.X.shape),i.reshape(s.X.shape)
    def coast(s,polys,rough=26,big=0,cuts=()):
        """signed distance to the shore, + inland"""
        from matplotlib.path import Path
        sd=np.full(s.X.shape,-1e9)
        for P in polys:
            cv=curve(P,True); d,_=s.dist(cv); ins=Path(cv[:,:2]).contains_points(s.P).reshape(s.X.shape); sd=np.maximum(sd,np.where(ins,d,-d))
        for P in cuts: sd=np.minimum(sd,-s.coast([P],0))
        return sd+(fbm(s.X/90,s.Z/90,4,s.seed+9)-.5)*2*rough+(fbm(s.X/290,s.Z/290,3,s.seed+19)-.5)*2*big
    def base(s,pts):
        """gentle altitude through control points (x,z,h)"""
        p=np.array(pts,float); g=np.c_[s.X[::8,::8].ravel(),s.Z[::8,::8].ravel()]
        v=RBFInterpolator(p[:,:2]/1000,p[:,2],kernel='thin_plate_spline',smoothing=.002)(g/1000).reshape(s.X[::8,::8].shape)
        return ndi.zoom(v,(s.nz/v.shape[0],s.nx/v.shape[1]),order=1,mode='nearest')[:s.nz,:s.nx]
    def add_ridge(s,P,sharp=1.25):
        """P: x,z,half width,height"""
        cv=curve(P); d,i=s.dist(cv); w=cv[i,2]*(.6+.4*s.hk); h=cv[i,3]*s.hk; end=ss(0,10,np.minimum(i,len(cv)-1-i)*1.0)*.5+.5
        q=np.clip(1-d/w,0,1)**sharp; r=ridged(s.X/95,s.Z/95,4,s.seed+31); m=fbm(s.X/210,s.Z/210,3,s.seed+37)
        v=h*q*(.5+.55*r)*(.72+.56*m)*end; s.H=np.maximum(s.H,s.H*.35+0)*0+s.H+v; s.ridge=np.maximum(s.ridge,q*np.minimum(1,h/60)*end)
    def add_river(s,P,valley=60,depth=3.5,kind=1,bank=.10):
        """P: x,z,width,water level. Lowers the land to its valley."""
        cv=curve(P); d,i=s.dist(cv); w=cv[i,2]/2; lv=cv[i,3]; lv=ndi.gaussian_filter(lv,1.5)
        lim=lv+1.2+np.maximum(0,d-w-6)*bank+np.maximum(0,d-w-valley)**1.25*.35; s.H=np.where(lim<s.H,lim+(s.H-lim)*ss(valley,valley*4,d-w)*.6,s.H)
        m=d<w; s.H=np.where(m,np.minimum(s.H,lv-depth*(1-(d/np.maximum(w,1))**2)-.3),s.H); s.water[m]=kind; s.wl=np.where(m,lv,s.wl); s.ridge*=ss(0,valley*.9,d-w)
    def add_lake(s,P,level,depth=8,kind=1,shore=.10):
        sd=s.coast([P],14); lim=level+.8+np.maximum(0,-sd)*shore; s.H=np.where(sd<0,np.where(-sd<90,np.minimum(s.H,lim+(s.H-lim)*ss(30,90,-sd)),s.H),np.minimum(s.H,level-1-np.minimum(sd*.15,depth))); s.water[sd>0]=kind; s.wl=np.where(sd>0,level,s.wl); s.ridge*=ss(0,60,-sd)
    def slope(s,sig=1.0):
        h=ndi.gaussian_filter(s.H,sig); gz,gx=np.gradient(h,C); return np.hypot(gx,gz)
    def graph(s,cost):
        n=s.nx*s.nz; I=np.arange(n).reshape(s.nz,s.nx); a=[];b=[];w=[]
        for dz,dx in((0,1),(1,0),(1,1),(1,-1)):
            A=I[:s.nz-dz,max(0,-dx):s.nx-max(0,dx)]; B=I[dz:,max(0,dx):s.nx+min(0,dx)]; c=(cost.ravel()[A]+cost.ravel()[B])/2*np.hypot(dx,dz)*C
            a.append(A.ravel());b.append(B.ravel());w.append(c.ravel())
        return coo_matrix((np.concatenate(w),(np.concatenate(a),np.concatenate(b))),shape=(n,n)).tocsr()
    def cell(s,x,z): return int(np.clip(z/C,0,s.nz-1))*s.nx+int(np.clip(x/C,0,s.nx-1))
    def regions(s,seeds,land,kr=26,kw=14):
        """seeds: list of lists of points. Grown by effort: ridges and water are dear, so borders settle on them."""
        cost=1+kr*np.clip(s.ridge*1.7,0,1)**1.5+kr*.5*ss(.45,1.1,s.slope(2))+kw*(s.water>0)+400*(~land)
        G=s.graph(cost); idx=[];own=[]
        for r,pts in enumerate(seeds):
            for p in pts: idx.append(s.cell(*p[:2])); own.append(r)
        d,_,src=dijkstra(G,directed=False,indices=idx,min_only=True,return_predecessors=True)
        lut=np.zeros(s.nx*s.nz,int); lut[idx]=own; return lut[src].reshape(s.X.shape)
    def roads(s,links,land,bridge=9):
        cost=1+5*ss(.12,.6,s.slope(2))+40*ss(.6,1.3,s.slope(2))+bridge*(s.water>0)+300*(~land)+2.2*fbm(s.X/60,s.Z/60,3,s.seed+77)
        out=[]
        for a,b in links:
            G=s.graph(cost); d,pr=dijkstra(G,directed=False,indices=s.cell(*a),return_predecessors=True); k=s.cell(*b); L=[]
            while k>=0: L.append(k); k=pr[k]
            L=np.array(L[::-1]); p=np.c_[(L%s.nx+.5)*C,(L//s.nx+.5)*C]; out.append(p); q=cost.ravel().copy(); q[L]=np.minimum(q[L],.35); cost=q.reshape(cost.shape)   # later roads join earlier ones
        return [np.c_[ndi.gaussian_filter1d(p[:,0],3,mode='nearest'),ndi.gaussian_filter1d(p[:,1],3,mode='nearest')] for p in out]
