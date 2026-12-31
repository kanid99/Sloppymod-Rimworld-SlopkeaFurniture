"""Block layouts: a piece built once from simple solids with real sizes, seen from the game's angle in each direction.
Units are tiles. x = right, n = away from the viewer, z = up. The game's view keeps the floor undistorted and lifts height up the
screen by K, so a point lands at screen height Q*n + K*z. A pixel's ray is followed down from above until it meets a solid."""
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as nd
K=.56; Q=.84                                        # Q: how much the game's view squashes depth
def box(p,c,h,r):                                      # centre, half sizes, corner radius
    q=[np.abs(p[i]-c[i])-h[i]+r for i in range(3)]; return np.sqrt(sum(np.maximum(a,0)**2 for a in q))+np.minimum(np.maximum(np.maximum(q[0],q[1]),q[2]),0)-r
def cyl(p,c,rad,hz,r): a=np.hypot(p[0]-c[0],p[1]-c[1])-rad+r; b=np.abs(p[2]-c[2])-hz+r; return np.hypot(np.maximum(a,0),np.maximum(b,0))+np.minimum(np.maximum(a,b),0)-r
def tilt(p,c,deg):                                      # into a frame leaning back by deg (its open face looks up and to the front)
    a=np.radians(deg); x,n,z=p[0]-c[0],p[1]-c[1],p[2]-c[2]; return x,n*np.cos(a)+z*np.sin(a),-n*np.sin(a)+z*np.cos(a)
def oblate(q,a,c): k0=np.sqrt((q[0]/a)**2+(q[1]/a)**2+(q[2]/c)**2); k1=np.sqrt((q[0]/a**2)**2+(q[1]/a**2)**2+(q[2]/c**2)**2); return k0*(k0-1)/np.maximum(k1,1e-6)
BLUE=(91,127,166); LBLUE=(128,164,200); DBLUE=(70,102,138); TAN=(198,150,98); DTAN=(150,108,66); BROWN=(120,84,52)
# front of the piece is towards -n
sc=lambda k:tuple(v*k for v in (100,140,182))
CHAIR=[('back',sc(1.0),lambda p:box(p,(0,.27,.29),(.41,.095,.29),.045)),
       ('left arm',sc(1.16),lambda p:box(p,(-.335,-.05,.19),(.075,.31,.19),.045)),
       ('right arm',sc(1.16),lambda p:box(p,(.335,-.05,.19),(.075,.31,.19),.045)),
       ('seat cushion',sc(.88),lambda p:box(p,(0,-.06,.20),(.275,.285,.06),.045)),
       ('base',sc(.66),lambda p:box(p,(0,-.03,.085),(.30,.315,.085),.02))]
C=(0,.05,.34); TL=20
def bowl(p): q=tilt(p,C,TL); return np.maximum(oblate(q,.41,.25),q[2])
def rim(p): q=tilt(p,C,TL); return np.hypot(np.hypot(q[0],q[1])-.395,q[2])-.036
def cush(p): q=tilt(p,C,TL); return oblate((q[0],q[1],q[2]-.04),.365,.125)
PAPASAN=[('round cushion',(91,127,166),cush),('rattan rim',(214,168,112),rim),('rattan bowl',(190,142,90),bowl),
         ('drum base',(176,130,82),lambda p:cyl(p,(0,-.06,.11),.25,.11,.02))]
ROT={'front':0,'facing right':1,'back':2}
def view(parts,v,px,span=1.08,lift=.42):
    """v: which way the piece is turned. Returns colour, and the part numbers."""
    xs=(np.arange(px)+.5)/px*span-span/2; X,Y=np.meshgrid(xs,-xs); Y=Y+span/2-lift        # screen: up is positive
    z=np.full_like(X,.75); hit=np.full(X.shape,-1); live=np.ones(X.shape,bool); L=np.hypot(1,K/Q)
    def world(z_):
        x,n=X,(Y-K*z_)/Q; k=ROT[v]                          # turn the piece: its front (-n) goes to the right, or away
        return (x,n,z_) if k==0 else ((n,-x,z_) if k==1 else (-x,-n,z_))
    F=lambda z_:np.stack([f(world(z_)) for _,_,f in parts])
    for _ in range(420):
        d=F(z); m=d.min(0); live&=(z>0); done=live&(m<.0012); hit[done]=d.argmin(0)[done]; live&=~done; z=np.where(live,z-np.maximum(m,.0022)*.72/L,z)
        if not live.any(): break
    e=.004; P=world(z); g=[]
    for i in range(3):
        a=list(P); b=list(P); a[i]=a[i]+e; b[i]=b[i]-e; g.append(np.stack([f(a) for _,_,f in parts]).min(0)-np.stack([f(b) for _,_,f in parts]).min(0))
    ln=np.sqrt(sum(q*q for q in g))+1e-9; up=g[2]/ln
    img=np.zeros(X.shape+(3,)); img[:]=(0,255,0); sh=np.clip(.70+.34*np.clip(up,0,1),0,1.04)
    for i,(_,c,_f) in enumerate(parts): img[hit==i]=(np.array(c)*sh[...,None])[hit==i]
    S=nd.binary_fill_holes(hit>=0); img[S&(hit<0)]=(38,52,70); id_=hit; edge=np.zeros_like(S)
    for ax in(0,1): d=np.diff(id_,axis=ax)!=0; q=np.zeros_like(S); (q[1:] if ax==0 else q[:,1:])[...]=d; edge|=q
    # a crease where the surface turns sharply
    img[nd.binary_dilation(edge&S,iterations=max(1,px//260))&S]=(30,38,50)
    d=nd.distance_transform_edt(S); img[S&(d<px*.031/span)]=0
    return img.clip(0,255).astype(np.uint8),hit
def sheet(parts,path):
    o=np.zeros((1024,1024,3),np.uint8); o[:]=(0,255,0); ids={}
    for v,(x,y) in(('front',(26,26)),('facing right',(518,26)),('back',(26,518))):
        im,h=view(parts,v,480); o[y:y+480,x:x+480]=im; ids[v]=(x,y,h)
        q=np.argwhere(h>=0); print(path,v,'tiles wide %.2f, tall %.2f'%((np.ptp(q[:,1])+1)/480*1.08,(np.ptp(q[:,0])+1)/480*1.08))
    Image.fromarray(o).save(path); return ids
if __name__=='__main__': sheet(CHAIR,'blocks/chair-blocks.png'); sheet(PAPASAN,'blocks/papasan-blocks.png')
