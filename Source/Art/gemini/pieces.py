"""Prototype sprites, second batch: swings (cut from the picture) and every joining piece, redrawn on exact tiles in the pictures' style."""
import sys, numpy as np
from PIL import Image
from scipy import ndimage as nd
from cutout import cut, CELL, WOOD, CLOTH, OUT
SS=3; N=CELL*SS; RING=6*SS
CW={'north':'east','east':'south','south':'west','west':'north'}; CCW={v:k for k,v in CW.items()}
OPP={'north':'south','south':'north','east':'west','west':'east'}; SIDES=('north','east','south','west'); BIT={'north':1,'east':2,'south':4,'west':8}
DIAG={('north','east'):1,('south','east'):2,('south','west'):4,('north','west'):8}
Yg,Xg=np.mgrid[0:N,0:N].astype(np.float32); Xg=(Xg+.5)/N; Yg=(Yg+.5)/N
TOP,FRONT,LINE,DEEP=.96,.77,.55,.42
STEEL=(176,184,188); STONE=(236,236,234); GLASS=(52,48,48); DARK=(50,46,44); HANDLE=(168,172,176); MAT=(84,102,74); SOIL=(92,66,44); CREAM=(236,226,204); STRIPE=(206,197,178)
class P:
    """One cell. v = light (tinted by the material where mask is 1); rgb = a fixed colour where mask is 0."""
    def __init__(s,fill=TOP):
        s.v=np.full((N,N),fill,np.float32); s.rgb=np.ones((N,N,3),np.float32); s.m=np.ones((N,N),bool); s.al=np.ones((N,N),bool)
    def put(s,q,c,col=None):
        s.v[q]=c; s.m[q]=col is None; s.rgb[q]=1 if col is None else np.array(col)/255.
    def box(s,x0,y0,x1,y1): return (Xg>=x0)&(Xg<x1)&(Yg>=y0)&(Yg<y1)
    def r(s,x0,y0,x1,y1,c,col=None): s.put(s.box(x0,y0,x1,y1),c,col)
    def frame(s,x0,y0,x1,y1,w,c,col=None):
        for q in((x0,y0,x1,y0+w),(x0,y1-w,x1,y1),(x0,y0,x0+w,y1),(x1-w,y0,x1,y1)): s.r(*q,c,col)
    def dot(s,x,y,r,c,col=None): s.put((Xg-x)**2+(Yg-y)**2<r*r,c,col)
    def glow(s,x0,y0,x1,y1,k=.08,sides='nesw',d=.16):
        q=s.box(x0,y0,x1,y1); e=np.ones((N,N),np.float32)
        for a,t in(('n',Yg-y0),('s',y1-Yg),('w',Xg-x0),('e',x1-Xg)):
            if a in sides: e=np.minimum(e,np.clip(t/d,0,1))
        s.v[q]*=(1-k*(1-e[q])**1.6)
    def fade(s,x0,y0,x1,y1,a,b):
        q=s.box(x0,y0,x1,y1); s.v[q]*=a+(b-a)*np.clip((Yg[q]-y0)/(y1-y0),0,1)
    def cushion(s,x0,y0,x1,y1,rad,c=1.0,k=.20,line=True,d=.13):
        cx,cy=(x0+x1)/2,(y0+y1)/2; qx=np.abs(Xg-cx)-(x1-x0)/2+rad; qy=np.abs(Yg-cy)-(y1-y0)/2+rad
        sd=-(np.hypot(np.maximum(qx,0),np.maximum(qy,0))+np.minimum(np.maximum(qx,qy),0)-rad); q=sd>0
        val=c*(1-k*(1-np.clip(sd/d,0,1))**1.7); s.put(q,val[q]); s.al|=q
        if line: s.put(q&(sd<.013),LINE)
    def finish(s,ctx=None,open_=(),empty=(),ring=RING,ringv=0.):
        """ctx: the 3x3-cell silhouette. Otherwise the cell's own, carried on over its joined sides."""
        p=RING+6
        if ctx is not None: big=ctx[N-p:2*N+p,N-p:2*N+p].copy(); big[p:-p,p:-p]=s.al
        else:
            big=np.pad(s.al,p,mode='edge')
            for d_ in open_: big[{'north':np.s_[:p],'south':np.s_[-p:],'west':np.s_[:,:p],'east':np.s_[:,-p:]}[d_]]=0
            for ns,ew in empty: big[(np.s_[:p] if ns=='north' else np.s_[-p:]),(np.s_[:p] if ew=='west' else np.s_[-p:])]=0
        big=np.pad(big,1); big[0]=big[1]; big[-1]=big[-2]; big[:,0]=big[:,1]; big[:,-1]=big[:,-2]
        d=nd.distance_transform_edt(big)[p+1:-p-1,p+1:-p-1] if not big.all() else np.full((N,N),1e6)
        k=d<ring; v=s.v*255; v=np.where(k,v*ringv,v); C=v[...,None]*s.rgb
        dn=lambda a:a.reshape(CELL,SS,CELL,SS,*a.shape[2:]).mean((1,3)); A=dn(s.al.astype(np.float32)); w=np.maximum(A,1e-3)
        M=dn((s.m&s.al&(~k|(ringv>0))).astype(np.float32))/w; C=dn(C*s.al[...,None])/w[...,None]
        return Image.fromarray(np.dstack([C,A*255]).clip(0,255).astype(np.uint8),'RGBA'),Image.fromarray((M*255).astype(np.uint8))
def save(name,r): r[0].save(f'{OUT}{name}.png'); r[1].save(f'{OUT}{name}_m.png')
def mirror(r): return r[0].transpose(0),r[1].transpose(0)
def ends(f,cw,ccw,back=False):
    o={f}|(set() if back else {OPP[f]})
    if cw=='o':o.add(CW[f])
    if ccw=='o':o.add(CCW[f])
    return o
S1=lambda o,s:''.join(q[0] for q in SIDES if q in o and q in s)

# ------------------------------------------------------------------ swings
W='pictures/swings-v1.jpg'
SW={'Daybed':[(50,75,356,317),(431,37,604,359),(679,102,975,318)],'Rattan':[(51,424,355,637),(435,390,604,678),(679,435,975,637)],'Platform':[(50,748,356,954),(438,709,604,985),(678,748,975,954)]}
ROPES={'south':((0,0,.10,.62),(.90,0,1,.62)),'east':((0,0,.16,.12),(.76,0,1,.13),(0,.55,.10,.72),(.78,.62,.94,.84)),'north':((0,0,.10,.60),(.90,0,1,.60))}
def swings():
    sc=1.94*CELL/306
    for k,bs in SW.items():
        for f,b in zip(('south','east','north'),bs):
            b=(b[0]-6,b[1]-6,b[2]+6,b[3]+6); size=min(max(b[2]-b[0],b[3]-b[1])*sc,2*CELL-10)
            sp,mk=cut(W,b,(),size,ring=6,mode='wood' if k=='Daybed' else 'cloth',close=k=='Daybed')
            if k=='Daybed':                                # the frame takes the wood; the mattress, pillows and ropes keep their colour
                a=np.array(Image.open(W).convert('RGB').crop(b).resize(sp.size,Image.LANCZOS)).astype(np.float32); hi=a.max(2); sat=(hi-a.min(2))/np.maximum(hi,1)
                g=np.array(sp).astype(np.float32); A=g[...,3]>8; dark=g[...,:3].max(2)<45
                cr=nd.binary_opening((hi>105)&(sat<.30)&(a[...,1]<a[...,0]+12),iterations=2); cr=nd.binary_dilation(cr,iterations=2)&(sat<.42)&(hi>70)
                h,w=hi.shape; X=np.arange(w)[None]*np.ones((h,1)); rope=np.zeros_like(cr)
                for (x0,y0,x1,y1) in ROPES[f]: rope[int(y0*h):int(y1*h),int(x0*w):int(x1*w)]=True
                rope&=(hi>105)&(sat<.505)&~cr; rope=nd.binary_closing(nd.binary_opening(rope,iterations=1),iterations=2); lum=(a*[.3,.59,.11]).sum(2); green=a[...,1]-np.maximum(a[...,0],a[...,2])>12
                wood=A&~cr&~rope&~green&~dark; L=nd.median_filter(lum,3); kv=np.clip(L/np.percentile(L[wood],88)*238,70,250); bad=~wood
                i=nd.distance_transform_edt(bad&~(hi<75),return_distances=False,return_indices=True); kv=kv[i[0],i[1]]
                hole=dark|green; out=np.where((A&~dark)[...,None],kv[...,None],g[...,:3])
                q=cr&~dark; out[q]=(np.array(CREAM)*np.clip(lum/222,.55,1.05)[...,None])[q]; q2=rope&~dark; out[q2]=(np.array((205,168,114))*np.clip(lum/172,.6,1.08)[...,None])[q2]
                gap=green&A&~dark; out[gap]=84
                g[...,:3]=out; mm=np.where(q|q2|dark,0,255).astype(np.uint8); sp=Image.fromarray(g.clip(0,255).astype(np.uint8),'RGBA'); mk=Image.fromarray(mm)
            if k=='Rattan':                                # rattan is lighter and yellower than the timber
                g=np.array(sp).astype(np.float32); q=np.array(mk)<128; g[...,:3][q]*=np.array((1.32,1.40,1.42)); sp=Image.fromarray(g.clip(0,255).astype(np.uint8),'RGBA')
            o=Image.new('RGBA',(2*CELL,2*CELL)); m=Image.new('L',(2*CELL,2*CELL)); at=((2*CELL-sp.width)//2,2*CELL-6-sp.height); o.paste(sp,at); m.paste(mk,at)
            save(f'Swing{k}_{f}',(o,m))
            if f=='east': save(f'Swing{k}_west',mirror((o,m)))

# ------------------------------------------------------------------ sectional sofa
# One sofa, four views. The back runs the whole length; the arm starts in front of it; both are flush with the seat.
# Heights, as they show on the side facing the viewer: back .47 of a cell, arm .24, seat .12.
ARM,BACKW=.19,.36; HB,HA,HS=.53,.76,.88; STEP=.14; FAR=.165   # the far arm in a side view: how much lower than the back it sits, and how much of it shows
def round_ends(t,f,st,back,top):
    r=.085
    for ns in('north','south'):
        for ew in('east','west'):
            if any(st.get(q)=='j' or (q==OPP[f] and back) or (q==f and 'c' in st.values()) for q in(ns,ew)): continue
            nx=Xg if ew=='west' else 1-Xg; ny=(Yg-top) if ns=='north' else 1-Yg; t.al&=~((nx<r)&(ny<r)&(np.hypot(r-nx,r-ny)>r))
SEAT,ATOP,AFACE=.93,1.0,.74
def shade_by(t,q,dist,w=.07,k=.20): z=q&(dist>=0)&(dist<w); t.v[z]*=(1-k*np.clip(1-dist/w,0,1)**1.5)[z]      # the soft shadow an arm casts on the seat
def arm(t,side,y0,y1,x0,x1,front):
    """side west/east: an arm running down the screen from y0 to y1, its front end showing if it faces us. north/south: across, x0 to x1."""
    if side in('west','east'):
        u,w=(0,ARM) if side=='west' else (1-ARM,1); e=HA+.05 if front else y1; shade_by(t,(Yg>y0)&(Yg<(HS if front else y1)),Xg-ARM if side=='west' else 1-ARM-Xg)
        t.cushion(u,y0,w,e,.08,ATOP,.17,d=.08)
        if front: t.cushion(u,HA,w,1,.05,AFACE,.16,d=.08)
    elif side=='north': shade_by(t,(Xg>x0)&(Xg<x1),Yg-y0-FAR); t.cushion(x0,y0,x1,y0+FAR,.07,ATOP,.17,d=.08)
    else: t.cushion(x0,HA-ARM,x1,HA+.05,.08,ATOP,.17,d=.08); t.cushion(x0,HA,x1,1,.05,AFACE,.16,d=.08)
def step_down(t,f,st,no,bk):
    """Cut away what is above the far arm, so the back stands up behind it."""
    if st.get('north')!='a': return
    y=no+STEP; r=.055; w='west' in bk; x=Xg if w else 1-Xg          # x runs from the back to the front
    t.al&=~((x>BACKW)&(Yg<y)); q=(x>BACKW-r)&(x<=BACKW)&(Yg<no+r); t.al&=~(q&(np.hypot(x-(BACKW-r),Yg-(no+r))>r))
    if 'c' not in st.values(): q=(x>1-r)&(Yg<y+r)&(Yg>=y); t.al&=~(q&(np.hypot(x-(1-r),Yg-(y+r))>r))
def corner_seat(t,f,st,back):
    """Two (or three) backs that meet: one shape turning the corner, a seam on the diagonal, one rear panel along the bottom."""
    B=BACKW; bk={OPP[f]}|{s for s in st if st[s]=='c'}; flush=back and OPP[f]; no=0 if (flush=='north' or 'north' not in bk and st.get('north')!='a') else .015; face='south' in bk and flush!='south'
    three='north' in bk and 'south' in bk; NB=.24 if three else .42; SB=(.44 if three else .34) if face else (.70 if three else .58)   # backs on both ends leave a narrower seat
    y0=NB-.06 if 'north' in bk else 0; y1=SB+.07 if 'south' in bk else 1; x0=B-.06 if 'west' in bk else 0; x1=1-B+.06 if 'east' in bk else 1
    t.cushion(x0,y0,x1,y1,.07,SEAT); sa=st.get('south')=='a'
    ax=(B-.05 if 'west' in bk else 0,1-B+.05 if 'east' in bk else 1)
    for s in st:                                       # an arm on the side that has no back
        if st[s]!='a': continue
        if s in('west','east'): arm(t,s,NB-.05 if 'north' in bk else 0,SB+.05 if 'south' in bk else 1,0,1,False)
        else: arm(t,s,no+(STEP if s=='north' else 0),0,*ax,False)
    bot=.60 if face or sa else 1; M=np.zeros((N,N),bool)
    if 'north' in bk: M|=t.box(0,no,1,NB)
    if 'south' in bk: M|=t.box(0,SB,1,bot)
    if 'west' in bk: M|=t.box(0,no,B,bot)
    if 'east' in bk: M|=t.box(1-B,no,1,bot)
    rad=.07*N; edt=lambda m:nd.distance_transform_edt(np.pad(m,2))[2:-2,2:-2]
    M=nd.distance_transform_edt(~(edt(M)>rad))<rad; d=edt(M)/N            # rounded outside corners
    t.v[M]=(.95*(1-.24*(1-np.clip(d/.13,0,1))**1.7))[M]; t.v[M&(d<.013)]=LINE
    for s,xo,xi,yo,yi in[(a,b,c,p,q) for a,b,c in(('west',0,B),('east',1,1-B)) for e,p,q in(('north',0.,NB),('south',.56 if face else 1.,SB)) if a in bk and e in bk]:   # the seam where two backs meet
        u=(Xg-xo)/(xi-xo); L=np.abs((Yg-yo)-(yi-yo)*u)/np.hypot(1,(yi-yo)/B); q=M&(L<.0065)&(u>.10)&(u<1); t.v[q]=LINE
        q=M&(L<.05)&(u>.05)&(u<1.0)&(L>=.0065); t.v[q]*=(1-.10*(1-L/.05))[q]
    if face: t.cushion(0,HB,1,1,.05,.80,.16)
    if sa: t.cushion(*((0,HB,B,1) if 'west' in bk else (1-B,HB,1,1)),.05,.80,.16)
    t.al[:]=True; t.al&=~t.box(0,0,1,no); round_ends(t,f,st,back,no); step_down(t,f,st,no,bk)
def seat(f,cw,ccw,back=''):
    if f=='west': return mirror(seat('east',ccw,cw,back))
    st={CW[f]:cw,CCW[f]:ccw}; corner='c' in(cw,ccw); post=back=='p'; t=P(.62); t.al[:]=False; B=BACKW; no=0.
    if post: t.cushion(0,0,1,1,.06); t.al[:]=True
    elif corner: corner_seat(t,f,st,back)
    else:
        no=.015 if (f=='south' and not back) or (f=='east' and st['north']=='a') else 0
        x0=ARM-.05 if st.get('west')=='a' else 0; x1=1-ARM+.05 if st.get('east')=='a' else 1
        if f=='south':
            t.r(0,.70,1,1,.60); t.cushion(x0,.36,x1,HS,.07,SEAT)
            for s in st:
                if st[s]=='a': arm(t,s,.36,1,0,1,True)
            t.cushion(0,no,1,.42,.075,.95,.24)
        elif f=='north':
            t.cushion(x0,0,x1,.64 if back else .42,.06,SEAT)
            for s in st:
                if st[s]=='a': arm(t,s,0,.64 if back else .42,0,1,False)
            if back: t.cushion(0,.58,1,1,.075,.95,.24)
            else: t.cushion(0,.34,1,.60,.07,.98,.18); t.cushion(0,HB,1,1,.05,.80,.16)
        else:
            sa=st['south']=='a'; t.cushion(B-.06,no+STEP+FAR-.05 if st['north']=='a' else 0,1,HA-ARM+.05 if sa else 1,.07,SEAT)
            if st['north']=='a': arm(t,'north',no+STEP,0,B-.05,1,False)
            if sa: arm(t,'south',0,0,B-.05,1,False)
            t.cushion(0,no,B,HB+.07 if sa else 1,.08,.95,.24)
            if sa: t.cushion(0,HB,B,1,.05,.80,.16)
        t.al[:]=True; t.al&=~t.box(0,0,1,no); round_ends(t,f,st,back,no); step_down(t,f,st,no,{OPP[f]})
    if not post: t.v[(t.v<.63)&(t.v>.61)]=LINE
    else:
        js=[s for s in st if st[s]=='j']
        if js:
            pr={OPP[f],js[0]}; px,py=(1. if 'east' in pr else 0.),(1. if 'south' in pr else 0.); d=.42-np.hypot(Xg-px,Yg-py); q=d>0
            t.v[q]=(.98*(1-.24*(1-np.clip(d/.14,0,1))**1.7))[q]; t.v[q&(d<.013)]=LINE
    o=set() if corner else {f}
    if not back: o.add(OPP[f])
    o|={s for s,x in st.items() if x!='j'}
    em=[]
    if corner and 'j' in(cw,ccw):
        j=CW[f] if cw=='j' else CCW[f]; pr={f,j}; em.append(('north' if 'north' in pr else 'south','east' if 'east' in pr else 'west'))
    return t.finish(open_=o,empty=em)

# ------------------------------------------------------------------ drag-to-shape pieces: table, desk, planter, rug
def ctx3(i,c):
    U=np.zeros((3,3),bool); U[1,1]=1; pos={'north':(0,1),'south':(2,1),'west':(1,0),'east':(1,2)}
    for s,b in BIT.items(): U[pos[s]]=bool(i&b)
    for (ns,ew),b in DIAG.items(): U[pos[ns][0],pos[ew][1]]=bool(i&BIT[ns] and i&BIT[ew] and not c&b)
    return np.repeat(np.repeat(U,N,0),N,1)
def up(U,h):                                        # what is left when the south edge moves up by h
    k=int(round(h*N)); return U if not k else U&np.vstack([U[k:],np.repeat(U[-1:],k,0)])
def inset(U,k):
    k=int(round(k*N)); return U&np.hstack([U[:,k:],np.repeat(U[:,-1:],k,1)])&np.hstack([np.repeat(U[:,:1],k,1),U[:,:-k]])
def edge(U):                                        # square-cornered distance in from the edge, in cells
    b=np.pad(U,N//3,mode='edge'); return nd.distance_transform_cdt(b,'chessboard')[N//3:-(N//3),N//3:-(N//3)].astype(np.float32)/N if not b.all() else np.full(U.shape,9.,np.float32)
mid=lambda a:a[N:2*N,N:2*N]
def variants():
    for i in range(16):
        for c in range(16):
            if all(not c&b or (i&BIT[ns] and i&BIT[ew]) for (ns,ew),b in DIAG.items()): yield i,c
def shape(kind,i,c):
    U=ctx3(i,c); S,Wt,Et=not i&4,not i&8,not i&2
    h1,h2={'Table':(.25,.14),'Desk':(.36,.13),'Planter':(.24,0),'Rug':(0,0)}[kind]
    t=P(); topc=up(U,h1); alc=up(U,h2)
    if kind=='Rug': body=inset(U,.075); topc=body
    e=mid(edge(topc)); T=mid(topc); t.al=mid(alc).copy()
    if kind!='Rug':
        t.v[~T]=FRONT; yy=mid(topc); gl=1-.10*(1-np.clip(e/.2,0,1))**1.6; t.v[T]*=gl[T]
        # the lip where the top ends
        k=int(.016*N); lip=~T&mid(np.vstack([np.zeros_like(topc[:k]),topc[:-k]])); t.v[lip]=LINE
    B=.12
    if kind=='Table':
        fld=T&(e>B)
        for y in(0,.25,.5,.75,1): t.v[fld&(np.abs(Yg-y)<.005)]=.70
        t.v[T&(np.abs(e-B)<.006)]=.66
        if S: t.v[~T&t.al&(Yg>.80)]*=.93
    if kind=='Desk':
        q=T&(e>.17); t.put(q,1.0,MAT); t.v[q]=(1-.12*(1-np.clip((e-.17)/.12,0,1))**1.5)[q]; t.put(T&(np.abs(e-.17)<.006),.80,MAT)
        if S: t.frame(.13,.69,.87,.84,.011,LINE); t.dot(.5,.765,.034,.34)
    if kind=='Planter':
        q=T&(e>B); t.put(q,1.0,SOIL); t.v[q]=(1-.30*(1-np.clip((e-B)/.10,0,1))**1.5)[q]
        t.v[q]*=.97
        t.v[T&(np.abs(e-B)<.007)]=.50; 
        if S: t.v[~T&(np.abs(Yg-.885)<.006)]=LINE
    if kind=='Rug':
        t.v[:]=.93; t.v[T&(e<.03)]=.80; q=T&(e>.10)&(e<.17); t.put(q,1.,STRIPE)
        fr=mid(U)&~T; t.put(fr,.93,STRIPE); lines=(np.mod(Yg*8,1)>.80)&fr; t.al&=~lines
        r,m=t.finish(ctx=None if False else U&(np.pad(t.al,N,constant_values=True)),ring=3*SS,ringv=.42); return r,m
    al=alc.copy()
    if S and kind in('Table','Desk'):
        y0=1-h2-.01
        for on,x0 in((Wt,.03),(Et,.80)):
            if on: t.r(x0,y0,x0+.17,1,.62); t.al|=t.box(x0,y0,x0+.17,1)
    return t.finish(ctx=al)

# ------------------------------------------------------------------ bench and divider
def bench(f,cw,ccw):
    o=ends(f,cw,ccw); t=P(); t.al[:]=False
    if f in('north','south'):
        x0,x1=(.02 if 'west' in o else 0),(.98 if 'east' in o else 1)
        t.al|=t.box(x0,.26,x1,.76); t.r(0,.66,1,.76,FRONT); t.r(0,.655,1,.667,LINE); t.r(0,.453,1,.465,LINE); t.glow(x0,.26,x1,.655,.10,S1(o,('east','west'))+'n')
        for s,x in(('west',.07),('east',.77)):
            if s in o: t.r(x,.76,x+.16,.90,.62); t.al|=t.box(x,.75,x+.16,.90)
    else:
        y0,y1=(.04 if 'north' in o else 0),(.80 if 'south' in o else 1); t.al|=t.box(.30,y0,.70,y1); t.r(.494,0,.506,y1,LINE); t.glow(.30,y0,.70,y1,.10,'ew'+S1(o,('north',)))
        if 'south' in o:
            t.r(0,.80,1,.89,FRONT); t.r(0,.795,1,.807,LINE); t.al|=t.box(.30,.79,.70,.89)
            for x in(.33,.54): t.r(x,.89,x+.13,.98,.62); t.al|=t.box(x,.88,x+.13,.98)
    return t.finish(open_=o)
def divider(i):
    J={s for s,b in BIT.items() if i&b}; o=set(SIDES)-J; t=P(); t.al[:]=False; ns=J&{'north','south'}; ew=J&{'east','west'}
    def rail(y0,y1): t.r(.37,y0,.63,y1,TOP); t.glow(.37,y0,.63,y1,.10,'ew',.07); t.al|=t.box(.37,y0,.63,y1)
    if 'north' in ns: rail(0,.5)
    if ns and not ew: rail(0 if 'north' in ns else .30,1 if 'south' in ns else .62)
    if ns=={'north'} and not ew: t.r(.37,.62,.63,.84,FRONT); t.r(.37,.615,.63,.63,LINE); t.al|=t.box(.37,.6,.63,.84)
    if ew or not ns:
        x0=0 if 'west' in ew else (.37 if ns else .03); x1=1 if 'east' in ew else (.63 if ns else .97)
        t.r(x0,.12,x1,.86,.58); t.al|=t.box(x0,.12,x1,.86)
        for c in(1/6,.5,5/6): t.r(max(x0,c-.085),.24,min(x1,c+.085),.76,.88); t.r(max(x0,c-.085),.24,min(x1,c+.085),.29,.70)
        t.r(x0,.12,x1,.24,TOP); t.r(x0,.232,x1,.244,LINE); t.r(x0,.74,x1,.86,.84); t.r(x0,.736,x1,.748,LINE)
        for s,x in(('west',x0),('east',x1-.10)):
            if s not in ew and not ns: t.r(x,.08,x+.10,.90,TOP); t.r(x,.20,x+.10,.90,.86); t.r(x+(.10 if s=='west' else -.012),.08,x+(.112 if s=='west' else 0),.90,LINE); t.al|=t.box(x,.08,x+.10,.90)
        if ns:
            t.r(.37,.12,.63,.86,.88); t.r(.37,.12,.63,.24,TOP); t.r(.365,.24,.377,.86,LINE); t.r(.623,.24,.635,.86,LINE)
            if 'south' in ns: rail(.12,1)
    return t.finish(open_=o)

# ------------------------------------------------------------------ tall kitchen units
def tall(kind,f,cw,ccw,back=False):
    if f=='west': return mirror(tall(kind,'east',ccw,cw,back))
    o=ends(f,cw,ccw,back); hs=S1(o,('east','west')); fr=kind=='Fridge'; col=STEEL if fr else None; t=P(); t.r(0,0,1,1,TOP if not fr else 1.04,col)
    y=.44 if fr else .52; bot='south' in o
    if f=='south':
        if kind=='Hutch':
            t.r(0,0,1,.15,TOP); t.fade(0,0,1,.15,.88,1); t.r(0,.15,1,.46,.60); t.r(0,.15,1,.165,LINE); t.r(0,.165,1,.23,DEEP)
            t.r(0,.29,1,.33,.86); t.r(0,.33,1,.40,DEEP); L=.08 if 'west' in o else .04; R=1-(.08 if 'east' in o else .04)
            t.r(0,.15,L,.46,.80); t.r(R,.15,1,.46,.80); t.r(L-.01,.165,L,.46,LINE); t.r(R,.165,R+.01,.46,LINE)
            t.r(0,.46,1,.79,1,STONE); t.r(0,.46,1,.51,.80,STONE); t.r(0,.76,1,.79,.84,STONE); t.r(0,.79,1,.805,LINE); t.r(0,.805,1,1,FRONT); t.fade(0,.805,1,1,1,.9)
        else:
            t.fade(0,0,1,y,.85,1); t.glow(0,0,1,y,.07,hs); t.r(0,y,1,y+.015,LINE,col); t.r(0,y+.015,1,1,FRONT if not fr else .84,col); t.fade(0,y+.015,1,1,1,.88)
            if kind=='Oven':
                for x in(.2,.4,.6,.8): t.dot(x,.605,.036,1,DARK)
                t.r(.10,.675,.90,.93,1,DARK); t.r(.125,.70,.875,.905,1.15,GLASS); t.r(.15,.725,.85,.755,1,HANDLE)
            else:
                for k in range(3): t.r(.34,.10+k*.05,.66,.118+k*.05,.50,STEEL)
                t.r(.493,y+.015,.507,1,.55,STEEL)
                for x in(.39,.565): t.r(x,.60,x+.045,.82,1,DARK)
    elif f=='north':
        if kind=='Hutch':
            t.r(0,0,1,.30,1,STONE); t.r(0,.28,1,.295,LINE); t.r(0,.295,1,y,TOP)
        t.glow(0,.295 if kind=='Hutch' else 0,1,y,.07,hs)
        if bot: t.r(0,y,1,y+.015,LINE,col); t.r(0,y+.015,1,1,FRONT if not fr else .84,col); t.fade(0,y+.015,1,1,1,.88); t.glow(0,y+.015,1,1,.07,hs)
        if fr:
            for k in range(3): t.r(.34,(.26 if bot else .78)+k*.05,.66,(.278 if bot else .798)+k*.05,.50,STEEL)
    else:
        yb=(.66 if fr else .74) if bot else 1
        if kind=='Hutch':
            t.r(0,0,.34,yb,TOP); t.r(.34,0,.355,yb,LINE); t.r(.355,0,.92,yb,1,STONE); t.r(.355,0,.41,yb,.80,STONE); t.r(.92,0,.935,yb,LINE); t.r(.935,0,1,yb,FRONT)
        else:
            t.r(.84,0,.855,yb,LINE,col); t.r(.855,0,1,yb,FRONT if not fr else .84,col)
            if kind=='Oven': t.r(.885,.16,.935,min(yb-.06,.84),1,DARK)
            else:
                for k in range(3): t.r(.08+k*.05,(yb/2-.15),.098+k*.05,yb/2+.15,.50,STEEL)
                t.r(.89,yb/2-.13,.925,yb/2+.13,1,DARK)
        t.glow(0,0,.84,yb,.08,S1(o,('north','west')))
        if bot: t.r(0,yb,1,yb+.015,LINE,col); t.r(0,yb+.015,1,1,FRONT if not fr else .84,col); t.fade(0,yb+.015,1,1,1,.88)
    for s,a in(('west',(0,.008)),('east',(.992,1))):
        if f in('north','south') and s not in o: q=t.box(a[0],0,a[1],1); t.v[q]*=.72
    for s,a in(('north',(0,.008)),('south',(.992,1))):
        if f=='east' and s not in o: q=t.box(0,a[0],1,a[1]); t.v[q]*=.72
    return t.finish(open_=o)
def counter(kind,f,cw,ccw,back=False):
    """Base cabinet, hob and sink: a pale worktop with the doors below it."""
    if f=='west': return mirror(counter(kind,'east',ccw,cw,back))
    o=ends(f,cw,ccw,back); hs=S1(o,('east','west')); t=P(); bot='south' in o; y=(.66 if f!='east' else .76) if bot else 1; xr=.93 if f=='east' else 1
    t.r(0,0,1,1,FRONT); t.r(0,0,xr,y,1,STONE); t.fade(0,0,xr,y,.90 if f!='east' else 1,1); t.glow(0,0,xr,y,.06,hs if f!='east' else S1(o,('north','west')))
    if f=='east': t.r(xr,0,xr+.013,y,LINE)
    if bot: t.r(0,y-.03,xr,y,.80,STONE); t.r(0,y,1,y+.014,LINE); t.fade(0,y+.014,1,1,1,.90); t.glow(0,y+.014,1,1,.07,hs)
    cy={'south':.33,'north':.33 if bot else .5}.get(f,(y-.03)/2 if bot else .5); cx=.5 if f!='east' else .47
    if kind=='Cabinet' and f=='south': pass
    if kind=='Hob':
        w,h=(.38,.235) if f!='east' else (.30,.31); t.r(cx-w,cy-h,cx+w,cy+h,1,DARK); t.frame(cx-w,cy-h,cx+w,cy+h,.012,1,(84,80,78))
        for sx in(-1,1):
            for sy in(-1,1): X,Y=cx+sx*w*.48,cy+sy*h*.48; r=.088 if sx*sy<0 else .072; t.dot(X,Y,r,1,(112,106,104)); t.dot(X,Y,r-.02,1,(66,61,60))
    if kind=='Sink':
        w,h=(.33,.21) if f!='east' else (.25,.28); t.r(cx-w,cy-h,cx+w,cy+h,.92,STEEL); t.frame(cx-w,cy-h,cx+w,cy+h,.012,.55,STEEL)
        a,b=w-.05,h-.05; t.r(cx-a,cy-b,cx+a,cy+b,.70,STEEL); t.glow(cx-a,cy-b,cx+a,cy+b,.35,'nesw',.09); t.dot(cx,cy,.03,1,DARK)
        if f=='south': t.r(cx-.025,cy-h-.03,cx+.025,cy-.02,.62,STEEL)
        elif f=='north': t.r(cx-.025,cy+.02,cx+.025,cy+h+.03,.62,STEEL)
        else: t.r(cx-w-.03,cy-.025,cx-.02,cy+.025,.62,STEEL)
    if f=='south':
        t.frame(.07,.735,.93,.925,.013,LINE); t.r(.493,.735,.507,.925,LINE)
        for x in(.41,.59): t.dot(x,.83,.032,.34)
    for s,a in(('west',(0,0,.008,1)),('east',(.992,0,1,1)),('north',(0,0,1,.008)),('south',(0,.992,1,1))):
        if s in(CW[f],CCW[f]) and s not in o: t.v[t.box(*a)]*=.72
    return t.finish(open_=o)
def wallcab(f,cw,ccw,back=False):
    if f=='west': return mirror(wallcab('east',ccw,cw,back))
    o=ends(f,cw,ccw,back); hs=S1(o,('east','west')); t=P(); t.al[:]=False; D=.36
    if f=='south':
        t.al|=t.box(0,0,1,D); t.r(0,.13,1,.143,LINE); t.r(0,.143,1,D,FRONT); t.glow(0,.143,1,D,.07,hs); t.r(.493,.15,.507,D,LINE)
        for x in(.41,.59): t.dot(x,.255,.030,.34)
        sh=t.box(0,D,1,D+.07)
    elif f=='north': t.al|=t.box(0,1-D,1,1); t.glow(0,1-D,1,1,.08,hs); t.r(0,1-D,1,1-D+.05,FRONT); t.r(0,1-D+.05,1,1-D+.062,LINE); sh=t.box(0,0,0,0)
    else:
        t.al|=t.box(0,0,D,1); t.r(D-.07,0,D,1,FRONT); t.r(D-.08,0,D-.07,1,LINE); t.glow(0,0,D-.08,1,.08,S1(o,('north',)))
        if 'south' in o: t.r(0,.76,D,1,FRONT); t.r(0,.755,D,.77,LINE)
        sh=t.box(D,0,D+.07,1)
    for s,a in(('west',(0,0,.008,1)),('east',(.992,0,1,1)),('north',(0,0,1,.008)),('south',(0,.992,1,1))):
        if s in(CW[f],CCW[f]) and s not in o: t.v[t.box(*a)]*=.72
    r,m=t.finish(open_=o); a=np.array(r); q=sh.reshape(CELL,SS,CELL,SS).mean((1,3))>.5; q&=a[...,3]<10; a[q]=(0,0,0,70); return Image.fromarray(a,'RGBA'),m

def bookend(east):
    """Drawn at a quarter of a cell, so everything is four times as heavy here: matte steel, a lit top and a darker front."""
    t=P(); t.al[:]=False; x0,x1,y0,y1=(.24,.76,.03,.97) if east else (.03,.97,.20,.80); f=y1-(.30 if east else .25)
    t.al|=t.box(x0,y0,x1,y1); t.r(0,0,1,1,1.,STEEL); t.r(0,f,1,1,.72,STEEL); t.r(0,f-.012,1,f+.012,.45,STEEL)
    for a in(x0,x1):
        for b in(y0,y1): r=.07; nx,ny=np.abs(Xg-a),np.abs(Yg-b); t.al&=~((nx<r)&(ny<r)&(np.hypot(r-nx,r-ny)>r))
    return t.finish(open_=SIDES,ring=15*SS)

if __name__=='__main__':
    want=set(sys.argv[1:]) or {'swings','shapes','bench','tall','bookends'}
    if 'swings' in want: swings()
    if 'sofa' in want:
        for f in SIDES:
            for a in 'ajc':
                for b in 'ajc':
                    for k in('','b','p'): save(f'Sectional_{f}_{a}{b}{k}',seat(f,a,b,k))
    if 'shapes' in want:
        for i,c in variants():
            for k in('Table','Desk','Planter','Rug'): save(f'{k}_{i}'+(f'_{c}' if c or k=='Rug' else ''),shape(k,i,c))
    if 'bench' in want:
        for f in SIDES:
            for a in 'oj':
                for b in 'oj': save(f'Bench_{f}_{a}{b}',bench(f,a,b))
        for i in range(16): save(f'Divider_{i}',divider(i))
    if 'tall' in want:
        for f in SIDES:
            for a in 'oj':
                for b in 'oj':
                    for k in(False,True):
                        for n in('Hutch','Oven','Fridge'): save(f'{n}_{f}_{a}{b}'+('b' if k else ''),tall(n,f,a,b,k))
                        for n in('Cabinet','Hob','Sink'): save(f'{n}_{f}_{a}{b}'+('b' if k else ''),counter(n,f,a,b,k))
                        save(f'WallCab_{f}_{a}{b}'+('b' if k else ''),wallcab(f,a,b,k))
    if 'bookends' in want:
        for k in('East','North'): bookend(k=='East')[0].save(f'{OUT}Bookend{k}.png')
