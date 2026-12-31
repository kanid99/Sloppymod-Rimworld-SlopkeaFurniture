"""The sectional in the painted chair's style: thinner back whose front shows, rounded padding, soft folds between a part's top and its front."""
import numpy as np
from PIL import Image
from scipy import ndimage as nd
import proto2 as P2
from proto2 import N,SS,CELL,RING,CW,CCW,OPP,SIDES,LINE,mirror
E=int(.2*N); G=N+2*E; Y,X=np.mgrid[0:G,0:G].astype(np.float32); X=(X-E+.5)/N; Y=(Y-E+.5)/N
ARM,B=.175,.23; TB=.185; HB,HA,HS=.675,.79,.86; DARK=.68; FAR=.115
class C:
    def __init__(s): s.v=np.full((G,G),LINE,np.float32); s.al=np.zeros((G,G),bool)
    @staticmethod
    def rnd(m,r):
        r=r*N; e=nd.distance_transform_edt(np.pad(m,2))[2:-2,2:-2]; return nd.distance_transform_edt(~(e>r))<r
    @staticmethod
    def bx(x0,y0,x1,y1): return (X>=x0)&(X<x1)&(Y>=y0)&(Y<y1)
    def part(s,m,c=1.,r=.05,k=.16,d=.10,fold=None,to=DARK,line=True):
        """A padded part. fold: the height on screen where its top turns into its front."""
        m=s.rnd(m,r); e=nd.distance_transform_edt(m)/N; v=c*(1-k*(1-np.clip(e/d,0,1))**1.8)
        if fold is not None: t=np.clip((Y-fold+.03)/.06,0,1); t=t*t*(3-2*t); v=v*(1+(to-1)*t)*(1-.07*t*np.clip((Y-fold)/.3,0,1))
        s.v[m]=v[m]
        if line: s.v[m&(e<.0125)]=LINE
    def hull(s,m,r=.115): s.al|=s.rnd(m,r)
    def shadow(s,m,dist,w=.06,k=.16): z=m&(dist>=0)&(dist<w); s.v[z]*=(1-k*(1-dist/w)[z]**1.4)
def post(f,cw,ccw):
    """Seats back-to-side round a square: no back, an all-round cushion, and a round post where they meet."""
    st={CW[f]:cw,CCW[f]:ccw}; t=C(); bx=t.bx; o=.2; op=(set() if 'c' in(cw,ccw) else {f})|{q for q in st if st[q]!='j'}; e=lambda q,v,w: v if q in op else w
    t.hull(bx(e('west',0,-o),e('north',0,-o),e('east',1,1+o),e('south',1,1+o)))
    if f=='south': t.v[bx(-o,.88,1+o,1+o)]=.50
    t.part(bx(0,0,1,.925 if f=='south' else 1),.90,.105,.24,fold=HS if f=='south' else None,to=.80)
    js=[q for q in st if st[q]=='j']
    if js:
        pr={OPP[f],js[0]}; px,py=(1. if 'east' in pr else 0.),(1. if 'south' in pr else 0.); r=np.hypot(X-px,Y-py); q=r<.42; d=(.42-r)
        t.shadow(~q,r-.42,.06,.16); t.v[q]=(1-.17*(1-np.clip(d/.11,0,1))**1.8)[q]; t.v[q&(d<.0125)]=LINE
    return out(t,None)
def seat(f,cw,ccw,back=''):
    if f=='west': return mirror(seat('east',ccw,cw,back))
    if back=='p': return post(f,cw,ccw)
    st={CW[f]:cw,CCW[f]:ccw}; cor='c' in(cw,ccw); bk={OPP[f]}|{q for q in st if st[q]=='c'}; fl=OPP[f] if back else None; t=C(); bx=t.bx; o=.2
    nb,sb,wb,eb=('north' in bk,'south' in bk,'west' in bk,'east' in bk); face=sb and fl!='south'; three=nb and sb
    no=0 if (fl=='north' or not(nb or st.get('north')=='a')) else .015
    S0,S1=((.675-TB,.675) if face else (1-TB,1)) if sb else (1,1)                                # the strip of back top along the bottom
    if three: S0=S0 if face else S0
    join=lambda q: st.get(q)=='j' or (cor and q==f) or q==fl                                       # carried on into the next tile
    ext=lambda q,v,out: out if join(q) else v
    x0,x1=ext('west',0,-o),ext('east',1,1+o); yt,yb=ext('north',no,-o),ext('south',1,1+o)
    front=f=='south' and not cor
    # ---- silhouette
    if f=='north' and not cor: t.hull(bx(x0,.05,x1,1.0) if face else bx(x0,.05,x1,1+o)); 
    elif st.get('north')=='a': t.hull(bx(x0,no+FAR,x1,yb)); 
    else: t.hull(bx(x0,yt,x1,yb))
    if st.get('north')=='a':                                                                       # the back stands up behind the far arm
        if wb: t.hull(bx(x0,no,B,yb),.09)
        if eb: t.hull(bx(1-B,no,x1,yb),.09)
    if f=='north' and not cor:
        for q,(u,w) in(('west',(0,ARM)),('east',(1-ARM,1))):
            if st[q]=='a': t.hull(bx(u,no,w,1),.08)
    # ---- seat
    ay=no+FAR; aN=st.get('north')=='a'; aS=st.get('south')=='a'; aW=st.get('west')=='a'; aE=st.get('east')=='a'
    sx0=B-.04 if wb else (ARM-.04 if aW else 0); sx1=1-B+.04 if eb else (1-ARM+.04 if aE else 1)
    sy0=.31 if nb else (ay+.15 if aN else (.05 if f=='north' and not cor else 0)); sy1=S0+.05 if sb else (HA-ARM+.05 if aS else (.925 if front else 1))
    if front: t.v[bx(-o,.88,1+o,1+o)]=.50
    t.part(bx(sx0,sy0,sx1,sy1),.90,.105,.24,fold=HS if front else None,to=.80)
    if f=='east' and not cor: t.shadow(bx(.9,sy0,1,sy1),1-X,.05,.14)
    # ---- the front of a back that faces us, above the seat
    if nb: t.part(bx(B-.03 if wb else 0,no+TB-.06,1-B+.03 if eb else 1,.375),.76,.07,.18,d=.09); q=bx(sx0,.375,sx1,.45); t.shadow(q,Y-.375,.07,.14)
    # ---- arms
    ax0=B-.03 if wb else 0; ax1=1-B+.03 if eb else 1
    if aN: t.part(bx(ax0,ay,ax1,ay+.205),1.,.08,.18,fold=ay+.135); t.shadow(bx(sx0,ay+.205,sx1,1),Y-ay-.205,.05,.12)
    for q,(u,w) in(('west',(0,ARM)),('east',(1-ARM,1))):
        if st.get(q)!='a': continue
        a0=.27 if nb else (no if f=='north' and not cor else 0); a1=S0+.06 if sb else 1
        t.shadow(bx(0,a0,1,a1),(X-w) if q=='west' else (u-X),.05,.14); t.part(bx(u,a0,w,a1),1.,.08,.18,d=.09,fold=HA if front else None)
    if aS: t.part(bx(ax0,HA-ARM+.01,ax1,1),1.,.08,.18,d=.09,fold=HA)
    # ---- the tops of the backs, one shape round the corners
    M=np.zeros((G,G),bool); end=.675 if (face or aS) else 1
    if nb: M|=bx(0,no,1,no+TB)
    if sb: M|=bx(0,S0,1,S1)
    if wb: M|=bx(0,no,B,end if not(sb and not face) else 1)
    if eb: M|=bx(1-B,no,1,end if not(sb and not face) else 1)
    if face: t.part(bx(0,HB-.05,1,1),DARK*1.0,.08,.20,d=.12); 
    if aS and not sb: t.part(bx(0,HB-.05,B,1) if wb else bx(1-B,HB-.05,1,1),DARK,.075,.18,d=.09)
    t.part(M,1.,.075,.17,d=.09)
    if face or aS:                                                                                  # the top rolls over into the rear panel
        z=(bx(0,HB-.045,1,HB+.03) if face else (bx(0,HB-.045,B,HB+.03) if wb else bx(1-B,HB-.045,1,HB+.03))); q=np.clip((Y-HB+.045)/.07,0,1); q=q*q*(3-2*q); inn=(X>.02)&(X<.98) if face else ((X>.02)&(X<B-.015) if wb else (X<.98)&(X>1-B+.015)); z&=inn; t.v[z]=(.985*(1-q)+DARK*.985*q)[z]
    em=None
    if cor and 'j' in(cw,ccw):
        j=CW[f] if cw=='j' else CCW[f]; pr={f,j}; em=(Y<.05 if 'north' in pr else Y>=1)&(X<0 if 'west' in pr else X>=1)
    return out(t,em)
def out(t,empty):
    """The cell itself, with the outline taken from the whole silhouette, so joined edges stay open."""
    s_=np.s_[E:E+N,E:E+N]; big=t.al if empty is None else t.al&~empty; d=nd.distance_transform_edt(big)[s_]; k=d<RING; A0=t.al[s_]; al=A0.astype(np.float32)
    v=np.where(k,0,t.v[s_]*255); dn=lambda a:a.reshape(CELL,SS,CELL,SS).mean((1,3)); A=dn(al); w=np.maximum(A,1e-3); V=dn(v*al)/w; MM=dn((A0&~k).astype(np.float32))/w
    return Image.fromarray(np.dstack([V,V,V,A*255]).clip(0,255).astype(np.uint8),'RGBA'),Image.fromarray((MM*255).astype(np.uint8))
if __name__=='__main__':
    import os
    os.makedirs('sofa2',exist_ok=True)
    for f in SIDES:
        for a in 'ajc':
            for b in 'ajc':
                for k in('','b','p'): r=seat(f,a,b,k); r[0].save(f'sofa2/Sectional_{f}_{a}{b}{k}.png'); r[1].save(f'sofa2/Sectional_{f}_{a}{b}{k}_m.png')
