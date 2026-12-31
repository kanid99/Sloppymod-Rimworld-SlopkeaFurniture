"""Prototype sprites from the Gemini pictures. Chairs are cut out; storage is redrawn on exact tiles from the picture's proportions."""
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage as nd
CELL=192; OUT='proto/'
WOOD=(150,107,69); CLOTH=(91,127,166)

# ---------------------------------------------------------------- cut-outs
def cut(sheet, box, erase=(), size=None, ring=6, mode='wood', close=False):
    im=Image.open(sheet).convert('RGB').crop(box); d=ImageDraw.Draw(im)
    for poly in erase: d.polygon([(x-box[0],y-box[1]) for x,y in poly],fill=(0,255,0))
    a=np.array(im).astype(np.float32); H,W=a.shape[:2]
    green=a[...,1]-np.maximum(a[...,0],a[...,2]); solid=green<70
    solid=nd.binary_opening(solid,iterations=1); l,n=nd.label(solid)
    if n>1: s=nd.sum(solid,l,range(1,n+1)); solid=l==(1+int(np.argmax(s)))
    if close:                                       # gaps in the back: dark wood behind the slats, not holes
        hole=nd.binary_fill_holes(solid)&~solid; grow=nd.binary_dilation(hole,iterations=5)&nd.binary_erosion(nd.binary_fill_holes(solid),iterations=9)
        a[grow]=(84,54,33); solid|=hole; im=Image.fromarray(a.astype(np.uint8))
    s=size/max(W,H); up=4
    # work at 4x the final size, so the edge and the outline come out smooth
    w,h=int(round(W*s*up)),int(round(H*s*up))
    m=np.array(Image.fromarray((solid*255).astype(np.uint8)).resize((w,h),Image.BICUBIC)).astype(np.float32)
    m=nd.gaussian_filter(m,1.6*up*s)>127
    rgb=np.array(im.resize((w,h),Image.BICUBIC)).astype(np.float32)
    ins=nd.distance_transform_edt(m)/up
    lum=rgb.max(2)
    black=(ins<ring)|((lum<50)&(ins<ring*2.2))
    # nothing green survives inside: take the nearest clean colour
    bad=(rgb[...,1]-np.maximum(rgb[...,0],rgb[...,2])>12)|black
    i=nd.distance_transform_edt(bad,return_distances=False,return_indices=True); rgb=rgb[i[0],i[1]]
    blue=rgb[...,2]>rgb[...,0]+4
    ref=np.array(WOOD if mode=='wood' else CLOTH,np.float32)
    grey=(rgb*[.3,.59,.11]).sum(2)
    # flat matte: calm the paint's small patches, keep the drawn lines
    calm=nd.median_filter(grey,size=int(3*up)|1); line=grey<calm-14; grey=np.where(line,np.maximum(grey+.30*(calm-grey),calm*.62),calm)
    out=np.zeros((h,w,3),np.float32); mask=np.zeros((h,w),np.float32)
    if mode=='wood':
        k=grey/np.percentile(grey[m&~black],90); out[:]=np.clip(k*238,60,250)[...,None]
    else:
        cl=blue&m; k=grey/np.percentile(grey[cl&~black],90)
        out[:]=np.clip(k*238,60,250)[...,None]; mask[cl]=1
        wd=~cl; kw=grey/np.percentile(grey[wd&m&~black],90); out[wd]=(kw[...,None]*np.array(WOOD))[wd]
    out[black]=0; mask[black]=0
    al=m.astype(np.float32)
    down=lambda v: v[:h//up*up,:w//up*up].reshape(h//up,up,w//up,up,*v.shape[2:]).mean((1,3))
    A=down(al); C=down(out*al[...,None])/np.maximum(A,1e-3)[...,None]; M=down(mask*al)/np.maximum(A,1e-3)
    sp=Image.fromarray(np.dstack([C,A*255]).clip(0,255).astype(np.uint8),'RGBA'); mk=Image.fromarray((M*255).astype(np.uint8))
    return sp,mk
def place(sp,mk,bottom):
    o=Image.new('RGBA',(CELL,CELL)); k=Image.new('L',(CELL,CELL)); x=(CELL-sp.width)//2; y=bottom-sp.height
    o.paste(sp,(x,y)); k.paste(mk,(x,y)); return o,k
S='chairs-v4.jpg'; P=6; b=lambda x0,y0,x1,y1:(x0-P,y0-P,x1+P,y1+P)
L=[(364,262),(397,276),(397,285),(412,322),(416,330),(364,330)]; R=[(617,262),(619,296),(611,304),(611,322),(652,322),(652,262)]
CH={('Wood','south'):(b(45,129,296,476),(),176),('Wood','east'):(b(375,126,650,475),(L,R),176),('Wood','north'):(b(731,186,975,475),(),176*301/359),
    ('Cloth','south'):(b(39,551,303,899),(),176),('Cloth','east'):(b(383,564,642,891),(),176*339/360),('Cloth','north'):(b(722,632,984,899),(),176*279/360)}
for (k,f),(bx,er,_) in CH.items():
    sc=176/359                                        # every view at one scale
    size=max(bx[2]-bx[0],bx[3]-bx[1])*sc
    sp,mk=cut(S,bx,er,size,ring=5,mode='wood' if k=='Wood' else 'cloth',close=(k,f)==('Wood','south'))
    o,m=place(sp,mk,186); m=Image.new('L',m.size,255) if k=='Wood' else m; o.save(f'{OUT}Rocker{k}_{f}.png'); m.save(f'{OUT}Rocker{k}_{f}_m.png')
    if f=='east':
        o.transpose(0).save(f'{OUT}Rocker{k}_west.png'); m.transpose(0).save(f'{OUT}Rocker{k}_west_m.png')

# ---------------------------------------------------------------- storage, on exact tiles
SS=4; N=CELL*SS; RING=6
Yg,Xg=np.mgrid[0:N,0:N].astype(np.float32); Xg=(Xg+.5)/N; Yg=(Yg+.5)/N
CW={'north':'east','east':'south','south':'west','west':'north'}; CCW={v:k for k,v in CW.items()}; OPP={'north':'south','south':'north','east':'west','west':'east'}
TOP,FRONT,FRAME,LINE,LIT,DEEP=.96,.77,.60,.54,1.0,.42
class T:
    def __init__(s): s.v=np.full((N,N),TOP,np.float32); s.cut=[]
    def r(s,x0,y0,x1,y1,c): s.v[(Xg>=x0)&(Xg<x1)&(Yg>=y0)&(Yg<y1)]=c
    def box(s,x0,y0,x1,y1,w,c):
        for q in((x0,y0,x1,y0+w),(x0,y1-w,x1,y1),(x0,y0,x0+w,y1),(x1-w,y0,x1,y1)): s.r(*q,c)
    def glow(s,x0,y0,x1,y1,k=.10,sides='nesw',d=.16):   # soft darker towards the edges of a panel
        m=(Xg>=x0)&(Xg<x1)&(Yg>=y0)&(Yg<y1); e=np.ones((N,N),np.float32)
        for q,t in(('n',Yg-y0),('s',y1-Yg),('w',Xg-x0),('e',x1-Xg)):
            if q in sides: e=np.minimum(e,np.clip(t/d,0,1))
        s.v[m]*=(1-k*(1-e[m])**1.6)
    def fade(s,x0,y0,x1,y1,a,b):                      # the game's own light: a surface gets lighter towards the viewer
        m=(Xg>=x0)&(Xg<x1)&(Yg>=y0)&(Yg<y1); s.v[m]*=(a+(b-a)*np.clip((Yg[m]-y0)/(y1-y0),0,1))
    def dot(s,x,y,r,c): s.v[(Xg-x)**2+(Yg-y)**2<r*r]=c
    def finish(s,open_):
        al=np.ones((N,N),bool); q=.022
        for x0,y0,x1,y1 in s.cut: al&=~((Xg>=x0)&(Xg<x1)&(Yg>=y0)&(Yg<y1))
        for sy,ny in(('north',Yg),('south',1-Yg)):
            for sx,nx in(('west',Xg),('east',1-Xg)):
                if sy in open_ and sx in open_: al&=~((nx<q)&(ny<q)&(np.hypot(q-nx,q-ny)>q))
        p=RING*SS+4; big=np.pad(al,p,mode='edge')          # a joined side carries on into the next tile
        if 'north' in open_: big[:p]=0
        if 'south' in open_: big[-p:]=0
        if 'west' in open_: big[:,:p]=0
        if 'east' in open_: big[:,-p:]=0
        d=nd.distance_transform_edt(big)[p:-p,p:-p]/SS
        v=np.where(d<RING,0,s.v*255); A=al.reshape(CELL,SS,CELL,SS).mean((1,3)); V=(v*al).reshape(CELL,SS,CELL,SS).mean((1,3))/np.maximum(A,1e-3)
        return Image.fromarray(np.dstack([V,V,V,A*255]).clip(0,255).astype(np.uint8),'RGBA')
def ends(f,cw,ccw):
    o={f,OPP[f]}
    if cw=='o':o.add(CW[f])
    if ccw=='o':o.add(CCW[f])
    return o
E=.031
def side(o,s): return ''.join(q[0] for q in ('north','south','east','west') if q in o and q in s)
def wardrobe(f,cw,ccw):
    o=ends(f,cw,ccw); t=T(); hs=side(o,('east','west'))
    if f in('north','south'):
        t.fade(0,0,1,.52,.83,1.0); t.glow(0,0,1,.52,.07,sides=hs); t.r(0,.52,1,.535,LINE); t.r(0,.535,1,1,FRONT)
        t.fade(0,.535,1,1,1.0,.86); t.glow(0,.535,1,1,.07,hs)
        if f=='south':
            t.box(.085,.605,.915,.905,.014,LINE); t.r(.492,.605,.508,.905,LINE)
            for x in(.40,.60): t.dot(x,.755,.042,.34)
        for q,x in(('west',0),('east',.992)):
            if q not in o: t.r(x,0,x+.008,.52,.74); t.r(x,.535,x+.008,1,.60)
    else:
        bot='south' in o; y=.75 if bot else 1
        t.glow(0,0,1,y,.10,sides='ew'+side(o,('north',)))
        if bot: t.r(0,y,1,y+.015,LINE); t.r(0,y+.015,1,1,FRONT); t.fade(0,y+.015,1,1,1.0,.88)
        else: t.r(0,.992,1,1,.74)
        if 'north' not in o: t.r(0,0,1,.008,.74)
    return t.finish(o)
def tray(f,cw,ccw,dividers,legs=False):
    """An open tray from above: a frame, a lit shelf, the back's shadow, and the strip under the shelf at the front."""
    o=ends(f,cw,ccw); t=T(); w=.115; h=w/2 if dividers else 0
    hs=side(o,('east','west')); vs='ns' if dividers else side(o,('north','south'))
    t.v[:]=FRAME; L=w if 'west' in o else h; R=1-(w if 'east' in o else h); U=w if 'north' in o else h; D=1-(w if 'south' in o else h)
    if f=='south':
        U,D=.10,.90; t.r(L,U,R,D,TOP); t.r(L,U,R,.25,DEEP); t.r(L,.25,R,.258,LINE); t.r(L,.70,R,.79,FRONT); t.r(L,.79,R,D,DEEP)
        t.glow(L,.26,R,.70,.10,'ns'+(hs if not dividers else 'ew'))
    elif f=='north':
        U,D=.10,.66; t.r(L,U,R,D,TOP); t.r(L,U,R,U+.03,LINE); t.glow(L,U,R,D,.10,'ns'+(hs if not dividers else 'ew')); t.r(0,.70,1,1,DEEP+.06); t.r(0,.70,1,.715,LINE-.12)
    else:
        b='south' in o; D=.80 if b else D; e=f=='east'; back,front=(L,R) if e else (R,L); sg=1 if e else -1
        L,R=(.10,.90); t.r(L,U,R,D,TOP)
        q=lambda x0,x1,c: t.r(min(x0,x1),U,max(x0,x1),D,c)
        B,F=(L,R) if e else (R,L)
        q(B,B+sg*.05,DEEP); q(F,F-sg*.09,DEEP); q(F-sg*.09,F-sg*.16,FRONT)
        if e: t.glow(L+.05,U,R-.16,D,.10,'ew'+vs)
        else: t.glow(L+.16,U,R-.05,D,.10,'ew'+vs)
        if dividers or 'north' in o: t.r(L,U,R,U+.035,DEEP)
        if b: t.r(0,.875,1,1,DEEP+.04)
    # the frame's own inner line, and a seam where two units meet
    if f=='south': t.box(L-.012,U-.012,R+.012,D+.012,.010,FRAME-.14) if (dividers) else [t.r(0 if 'west' not in o else L-.012,U-.012,1 if 'east' not in o else R+.012,U,LINE)]+([t.r(L-.012,U,L,D,LINE)] if 'west' in o else [])+([t.r(R,U,R+.012,D,LINE)] if 'east' in o else [])
    if dividers:
        if f in('north','south'):
            if 'west' not in o: t.r(0,0,.007,1,FRAME-.12)
            if 'east' not in o: t.r(.993,0,1,1,FRAME-.12)
        else:
            if 'north' not in o: t.r(0,0,1,.007,FRAME-.12)
            if 'south' not in o: t.r(0,.993,1,1,FRAME-.12)
    if not dividers:                                   # a bookcase stands on corner feet and has square end posts
        if f in('south','north'):
            t.cut.append((.13 if 'west' in o else -1,.945,.87 if 'east' in o else 2,2))
            for q,x0,x1 in(('west',0,w),('east',1-w,1)):
                if q in o:
                    t.r(x0,0,x1,1,FRAME); t.r(x0,(.84 if f=='south' else .72),x1,1,DEEP+.04)
                    None
        elif 'south' in o: t.cut.append((.22,.96,.78,2))
    if f=='south' and dividers: t.r(0,.935,1,1,DEEP+.04)
    return t.finish(o)
for f in CW:
    for cw in 'oj':
        for ccw in 'oj':
            wardrobe(f,cw,ccw).save(f'{OUT}Wardrobe_{f}_{cw}{ccw}.png'); tray(f,cw,ccw,True).save(f'{OUT}Shelf_{f}_{cw}{ccw}.png'); tray(f,cw,ccw,False).save(f'{OUT}Bookcase_{f}_{cw}{ccw}.png')

# ---------------------------------------------------------------- the sheet
def tint(p,col,m=None):
    im=Image.open(OUT+p+'.png').convert('RGBA'); a=np.array(im).astype(np.float32); k=np.array(Image.open(OUT+m+'.png')).astype(np.float32)[...,None]/255 if m else 1
    a[...,:3]=a[...,:3]*((np.array(col)/255.)*k+(1-k)); return Image.fromarray(a.clip(0,255).astype(np.uint8),'RGBA')
def sheet(path,bg=(112,106,90),px=CELL,green=False):
    F=['south','east','north','west']; bgc=(0,255,0) if green else bg
    o=Image.new('RGBA',(CELL*13,CELL*7),bgc+(255,))
    for i,f in enumerate(F):
        o.alpha_composite(tint(f'RockerWood_{f}',WOOD),(int(CELL*(i*1.3+.2)),int(CELL*.15))); o.alpha_composite(tint(f'RockerCloth_{f}',CLOTH,f'RockerCloth_{f}_m'),(int(CELL*(i*1.3+5.7)),int(CELL*.15)))
    for r,k in enumerate(('Wardrobe','Shelf','Bookcase')):
        x=.2; y=1.5+r*1.35
        for f in('south','north'):
            for i in range(3):
                st={'west':'j' if i>0 else 'o','east':'j' if i<2 else 'o'}; o.alpha_composite(tint(f'{k}_{f}_{st[CW[f]]}{st[CCW[f]]}',WOOD),(int(CELL*(x+i)),int(CELL*y)))
            x+=3.4
        for f in F: 
            if f in('south',): o.alpha_composite(tint(f'{k}_{f}_oo',WOOD),(int(CELL*x),int(CELL*y))); x+=1.4
    for j,k in enumerate(('Wardrobe','Shelf','Bookcase')):
        for h,f in enumerate(('east','west')):
            for i in range(3):
                st={'north':'j' if i>0 else 'o','south':'j' if i<2 else 'o'}; o.alpha_composite(tint(f'{k}_{f}_{st[CW[f]]}{st[CCW[f]]}',WOOD),(int(CELL*(8.6+j*1.45+0*h)),int(CELL*(1.5+i+h*0)))) if h==0 else None
    o=o.crop((0,0,o.width,int(CELL*5.6))); s=px/CELL
    o.convert('RGB').resize((int(o.width*s),int(o.height*s)),Image.LANCZOS).save(path)
sheet('/tmp/rev/p1.png',px=120); sheet('/tmp/rev/p1s.png',px=56)
