"""Block layouts for the hanging swings and the rocking chairs."""
import numpy as np, sys
from PIL import Image
import blocks as K
from blocks import box,cyl,tilt,oblate,view
W1,W2,W3,W4=(176,122,78),(150,102,64),(122,82,50),(84,56,36); CRE,CR2=(236,226,204),(216,204,180); BL,BL2,BL3=(100,140,182),(116,160,206),(74,106,140); TAN,TA2=(210,164,110),(184,138,88); ROPE=(214,180,128)
U=np.maximum; mn=lambda *f:(lambda p:np.minimum.reduce([g(p) for g in f]))
def lean(p,c,h,r,deg): q=tilt(p,c,deg); return box(q,(0,0,0),h,r)
def rope(x,n,z0,z1): return lambda p:cyl(p,(x,n,(z0+z1)/2),.034,(z1-z0)/2,.02)
def ropes(bx,bn,fz,bz,z0=.05): return ('ropes',ROPE,mn(rope(-bx,-bn,z0,fz),rope(bx,-bn,z0,fz),rope(-bx,bn,z0,bz),rope(bx,bn,z0,bz)))
def pillow(x,n,z,c,name): return (name,c,lambda p:oblate(tilt((p[0]-x,p[1],p[2]),(0,n,z),-52),.21,.085))
DAY=[ropes(.93,.30,.52,.86),
 ('rail',W1,lambda p:box(p,(0,.33,.56),(.90,.055,.055),.02)),('posts',W1,mn(*[(lambda x:(lambda p:box(p,(x,.33,.32),(.06,.06,.32),.02)))(x) for x in(-.90,.90)])),
 ('slats',W2,mn(*[(lambda x:(lambda p:box(p,(x,.325,.32),(.10,.03,.24),.01)))(x) for x in(-.60,-.20,.20,.60)])),('back panel',W4,lambda p:box(p,(0,.35,.30),(.86,.015,.24),.005)),
 ('arms',W1,mn(*[(lambda x:(lambda p:box(p,(x,.0,.34),(.06,.33,.04),.02)))(x) for x in(-.90,.90)])),('front posts',W2,mn(*[(lambda x:(lambda p:box(p,(x,-.30,.19),(.05,.05,.17),.02)))(x) for x in(-.90,.90)])),
 ('mattress',CRE,lambda p:box(p,(0,-.02,.20),(.83,.30,.075),.05)),('deck',W2,lambda p:box(p,(0,0,.075),(.93,.36,.06),.02)),
 pillow(-.60,.20,.36,CR2,'left pillow'),pillow(.60,.20,.36,CR2,'right pillow')]
def shell(p):
    t=np.clip((p[1]+.10)/.34,0,1); h=.24+.32*t*t*(3-2*t); o=box(p,(0,0,.33),(.95,.385,.33),.20); i=box(p,(0,-.0,.45),(.855,.30,.36),.15); return U(U(o,-i),(p[2]-h)*.62)
RAT=[ropes(.90,.27,.50,.88,.10),('rattan basket',TAN,shell),('cushion',BL,lambda p:box(p,(0,-.02,.17),(.86,.31,.075),.06)),pillow(-.58,.17,.33,BL2,'left pillow'),pillow(.58,.17,.33,BL2,'right pillow')]
PLA=[ropes(.89,.33,.42,.62),('cushion',BL,lambda p:box(p,(0,0,.17),(.80,.31,.07),.06)),('deck',W1,lambda p:box(p,(0,0,.06),(.97,.42,.055),.02)),pillow(-.56,.15,.31,BL2,'left pillow'),pillow(.56,.15,.31,BL2,'right pillow')]
def runner(x):                                          # a curved foot: part of a big wheel's rim
    def f(p): R=.85; q=np.hypot(p[1]-.02,p[2]-R-.0)-R+.03; return np.maximum.reduce([np.abs(q)-.034,np.abs(p[0]-x)-.042,np.abs(p[1]-.02)-.44])
    return f
def bk(f,z=.24,n=.24,d=12): return lambda p:f(tilt(p,(0,n,z),d-0) if 0 else (p[0],(p[1]-n)*np.cos(np.radians(d))-(p[2]-z)*np.sin(np.radians(d)),(p[1]-n)*np.sin(np.radians(d))+(p[2]-z)*np.cos(np.radians(d))))
ROCK=[('back rail',W1,bk(lambda q:box(q,(0,0,.50),(.33,.04,.06),.03))),('back posts',W1,bk(mn(*[(lambda x:(lambda q:box(q,(x,0,.25),(.045,.045,.30),.02)))(x) for x in(-.30,.30)]))),
 ('back slats',W2,bk(mn(*[(lambda x:(lambda q:box(q,(x,0,.24),(.065,.025,.24),.01)))(x) for x in(-.165,0,.165)]))),('back panel',W4,bk(lambda q:box(q,(0,.02,.24),(.28,.01,.23),.004))),
 ('arms',W1,mn(*[(lambda x:(lambda p:box(p,(x,-.02,.40),(.055,.30,.032),.025)))(x) for x in(-.355,.355)])),('arm posts',W2,mn(*[(lambda x:(lambda p:box(p,(x,-.24,.24),(.036,.036,.16),.01)))(x) for x in(-.345,.345)])),
 ('seat',W1,lambda p:box(p,(0,-.05,.235),(.315,.29,.04),.03)),('legs',W3,mn(*[(lambda x,n:(lambda p:box(p,(x,n,.13),(.036,.036,.10),.01)))(x,n) for x in(-.27,.27) for n in(-.24,.18)])),('runners',W2,mn(runner(-.30),runner(.30)))]
GLI=[('back',BL,bk(lambda q:box(q,(0,0,.26),(.33,.085,.32),.075))),('wings',BL2,bk(mn(*[(lambda x:(lambda q:box(q,(x,-.07,.33),(.06,.12,.21),.055)))(x) for x in(-.33,.33)]))),
 ('arms',BL2,mn(*[(lambda x:(lambda p:box(p,(x,-.07,.31),(.075,.27,.085),.065)))(x) for x in(-.345,.345)])),('arm sides',BL3,mn(*[(lambda x:(lambda p:box(p,(x,-.06,.20),(.05,.25,.09),.03)))(x) for x in(-.345,.345)])),
 ('seat cushion',BL,lambda p:box(p,(0,-.10,.235),(.275,.28,.075),.065)),('seat frame',BL3,lambda p:box(p,(0,-.05,.14),(.30,.29,.05),.03)),('wooden base',W2,lambda p:box(p,(0,-.01,.05),(.34,.34,.045),.03))]
def render(parts,v,px,span):
    n=int(round(span*px)); im,h=view(parts,v,n,span,.98 if span>1.5 else .52); q=np.argwhere(h>=0); (a,b),(c,d)=q.min(0),q.max(0)+1
    assert a>0 and b>0 and c<n and d<n,('cut off',v); return im[a:c,b:d]
def lay(rows,path,gap):
    """rows: lists of (picture, middle x). Each row stands on its own ground line."""
    o=np.zeros((1024,1024,3),np.uint8); o[:]=(0,255,0); y=gap; where=[]   # see-through gaps are filled dark brown afterwards
    for r in rows:
        hh=max(i.shape[0] for i,_ in r)
        for i,cx in r: x=int(cx-i.shape[1]/2); yy=y+hh-i.shape[0]; o[yy:yy+i.shape[0],x:x+i.shape[1]]=i; where.append((x,yy,x+i.shape[1],yy+i.shape[0]))
        y+=hh+gap
    print(path,'bottom',y,where); o[(o==(38,52,70)).all(2)]=(62,42,28); Image.fromarray(o).save(path); return where
if __name__=='__main__':
    import json
    px=172; S=[DAY,RAT,PLA]; w={}
    w['swings']=lay([[(render(p,'front',px,2.4),260),(render(p,'back',px,2.4),764)] for p in S]+[[(render(p,'facing right',px,2.4),x) for p,x in zip(S,(190,512,834))]],'blocks/swings-blocks.png',22)
    px=330; w['rockers']=lay([[(render(p,v,px,1.5),x) for v,x in zip(('front','facing right','back'),(180,512,844))] for p in(ROCK,GLI)],'blocks/rockers-blocks.png',90)
    json.dump(w,open('blocks/where.json','w'))
    a,b=Image.open('blocks/swings-blocks.png'),Image.open('blocks/rockers-blocks.png'); o=Image.new('RGB',(2060,1024)); o.paste(a,(0,0)); o.paste(b,(1036,0)); o.save('pictures/b.png')
