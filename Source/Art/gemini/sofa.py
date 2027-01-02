"""The sectional, cut from Gemini's painted couches. Every piece samples the paintings; joined edges are blended into one shared seam, so any run fits."""
import json, os, numpy as np
from PIL import Image
from scipy import ndimage as nd
CELL=192; Q=2; M=CELL*Q; OUT='sprites/'
CW={'north':'east','east':'south','south':'west','west':'north'}; CCW={v:k for k,v in CW.items()}; OPP={'north':'south','south':'north','east':'west','west':'east'}; SIDES=('north','east','south','west')
yy,xx=np.mgrid[0:M,0:M]; yy=(yy+.5)/M; xx=(xx+.5)/M
W=json.load(open('blocks/couch-where.json')); PIC={}
for k in W:
    a=np.array(Image.open(f'blocks/{k}-painted.jpg').convert('RGB').resize((1024,1024),Image.LANCZOS)).astype(np.float32); g=a[...,1]-np.maximum(a[...,0],a[...,2]); A=1-np.clip((g-12)/215,0,1); B=a[...,2]; B=np.minimum(B,255*A)
    fab=(A>.99)&(B>60); PIC[k]=np.stack([A,B/np.percentile(B[fab],96)*.985],0)
def groups(p):
    """The separate couches in a picture, as boxes."""
    a=np.array(Image.open(p).convert('RGB').resize((1024,1024),Image.LANCZOS)).astype(int); g=a[...,1]-np.maximum(a[...,0],a[...,2]); l,n=nd.label(nd.binary_opening(g<110,iterations=2)); o=[]
    for i,b in enumerate(nd.find_objects(l)):
        if (l[b]==i+1).sum()>8000: o.append((b[1].start,b[0].start,b[1].stop,b[0].stop))
    return o
WHERE={}
for k in W:                                             # Gemini may move or resize a whole couch: find each where it landed
    G0=groups(f'blocks/{k}-blocks.png'); G1=groups(f'blocks/{k}-painted.jpg'); assert len(G0)==len(G1),(k,len(G0),len(G1)); c=lambda b:np.array(((b[0]+b[2])/2,(b[1]+b[3])/2))
    for n,X,Y,p in W[k]:
        if n.startswith('Sectional_west'): continue
        m=np.array((X+p/2,Y+p/2)); i=next(i for i,b in enumerate(G0) if b[0]-9<=m[0]<=b[2]+9 and b[1]-9<=m[1]<=b[3]+9); b=G0[i]; q=min(G1,key=lambda q:np.hypot(*(c(q)-c(b)))+40*abs((q[2]-q[0])/(q[3]-q[1])-(b[2]-b[0])/(b[3]-b[1])))
        sx,sy=(q[2]-q[0])/(b[2]-b[0]),(q[3]-q[1])/(b[3]-b[1]); WHERE[n]=(k,q[0]+(X-b[0])*sx,q[1]+(Y-b[1])*sy,p*sx,p*sy)
        if __name__=='__main__': print(n,'scale %.3f x %.3f'%(sx,sy),'moved',int(q[0]-b[0]),int(q[1]-b[1]))
def cell(name,y=None,x=None,m=None):
    """One painted cell, read at the given coordinates. m: how far outside the cell to start, on the sides with an outline."""
    k,X,Y,p,py=WHERE['Sectional_'+name]; y=yy if y is None else y; x=xx if x is None else x; r=max(.3,p/M*.45)
    return np.stack([nd.map_coordinates(nd.gaussian_filter(c,r),[Y+y*py-.5,X+x*p-.5],order=1,mode='nearest') for c in PIC[k]])
def out_from(t,open0,open1,m=.014):
    """Coordinates that take in the little the paint went over the edge, on open sides only."""
    if open0: t=np.where(t<.12,-m+t/.12*(.12+m),t)
    if open1: t=np.where(t>.88,1+m-(1-t)/.12*(.12+m),t)
    return t
mir=lambda t:t[:,:,::-1]
ramp=lambda d,w:np.clip(1-d/w,0,1)**2*(3-2*np.clip(1-d/w,0,1))
BL=.085
def remap(t,y,x): return np.stack([nd.map_coordinates(c,[y*M-.5,x*M-.5],order=1,mode='nearest') for c in t])
def turn(r):
    """Above the seat the two backs are one padded shape: the light top rolls softly into the front of the long back. The dark line beside the seat stops at the seat."""
    col=r[1][:,int(.36*M)-3:int(.36*M)+3].mean(1); lit=r[1][int(.42*M):int(.60*M),int(.10*M):int(.14*M)].mean(); ys=(np.arange(M)+.5)/M; sm=lambda t:(lambda c:c*c*(3-2*c))(np.clip(t,0,1))
    dx,dy,R=xx-.197,yy-.197,.075; d=np.where((dx<R)&(dy<R),R-np.hypot(R-dx,R-dy),np.minimum(dx,dy)); s=sm((d+.022)/.05)             # the inside of the bend, rounded
    yl=ys[int(.30*M)+int(np.argmin(col[int(.30*M):int(.46*M)]))]; xl=crease(r,.55); C=.065; cx,cy=xl+C,yl+C
    D=np.where((xx<cx)&(yy<cy),C-np.hypot(xx-cx,yy-cy),np.minimum(xx-xl,yy-yl)); face=np.interp(yl+D,ys,np.where(ys<.25,col[int(.25*M)],col)); n=lit*(1-s)+face*s      # the painted shading above and below the seat line, led round the bend
    k=np.clip((xx-.135)/.02,0,1)*sm((.36-xx)/.09)*np.clip((yy-.09)/.03,0,1)*sm((cy+.07-yy)/.09); r=r.copy(); r[1]=r[1]*(1-k)+n*k; return r
def flow(t):
    """The top left corner: the side back runs on up into the long back, as one shape, instead of starting below it like an arm."""
    E=remap(cell('east_jj',yy,out_from(xx,True,True)),.30+yy*.4,xx); y0=.095+.095*np.clip((xx-.165)/.04,0,1); wy=np.clip((yy-y0)/(.06-.03*np.clip((xx-.165)/.04,0,1)),0,1)*(1-np.clip((yy-.56)/.14,0,1)); wy=wy*wy*(3-2*wy)
    wx=1-np.clip((xx-.245)/.03,0,1); r=t*(1-wx*wy)+E*(wx*wy)
    d=np.hypot((xx-.235)/1,(yy-.185)/1); q=(xx<.27)&(yy<.20)&(yy>.09)&(xx>.09)                       # the top of the bend stays as light as the two backs
    lit=.985*(1-.12*np.clip((np.minimum(xx-.09,.15)/.15),0,1)*np.clip((yy-.16)/.04,0,1)); w=np.clip((.262-xx)/.03,0,1)*np.clip((.200-yy)/.025,0,1)*q; r[1]=np.maximum(r[1],lit*w*r[0]); return turn(r)
NEAR=(.600,.745,.94,1.0); NEAR2=(.700,.805,.94,1.0)               # seen from the side: where the near arm starts, its top ends and it meets the floor, as painted and as used
FAR=(.335,.47); FAR2=(.300,.47)                           # the same for the far arm's end
def sides(t,n,s):
    """Side views: the painted near arm was as big as the seat, like a step. It's lower here, the far arm is slimmer, and the seat as deep as in the front view."""
    new=[0,.20]; old=[0,.20]
    if n=='a': new.append(FAR2[0]); old.append(FAR[0])
    new.append(.47); old.append(.47)
    if s=='a': new+=NEAR2; old+=NEAR
    else: new.append(1.); old.append(1.)
    y=np.interp(yy,new,old); y=nd.gaussian_filter1d(y,5,axis=0,mode='nearest'); w=np.clip((xx-.195)/.05,0,1); w=w*w*(3-2*w); return remap(t,yy*(1-w)+y*w,xx)
def base(f,cw,ccw):
    """A painted piece as it is: only ends, runs, and corners with a run on the other side."""
    if f in('south','north'):
        w,e=(cw,ccw) if f=='south' else (ccw,cw); O=lambda s:s!='j'
        if (w,e) in(('a','j'),('j','a'),('c','j'),('j','c')) :
            if e!='j': return mir(base(f,*( (e,w) if f=='south' else (w,e))[::1]) ) if 0 else mir(base(f,'j' if f=='north' else e,e if f=='north' else 'j'))
            r=cell(f'{f}_'+(w+e if f=='south' else e+w),out_from(yy,f=='south' or w=='a',f=='north' or w=='a'),out_from(xx,True,False)); return flow(r) if f=='south' and w=='c' else r
        if (w,e)==('j','j'): t=cell(f'{f}_jj',out_from(yy,True,True)); return t
        if (w,e)==('a','a'): t=cell(f'{f}_aa',out_from(yy,True,True),out_from(xx,True,True)); return (t+mir(t))/2 if 0 else t
    if f=='east':
        n,s=ccw,cw
        if (n,s)==('j','j'): return cell('east_jj',yy,out_from(xx,True,True))
        if (n,s)==('a','j'): return sides(cell('east_ja',out_from(yy,True,False),out_from(xx,True,True)),n,s)
        if (n,s)==('j','a'): return sides(cell('east_aj',out_from(yy,False,True),out_from(xx,True,True)),n,s)
        if (n,s)==('a','a'): return sides(cell('east_aa',out_from(yy,True,True),out_from(xx,True,True)),n,s)
        if (n,s)==('c','j'): return base('south','c','j')              # the same corner, seen from its other seat
        if (n,s)==('j','c'): return base('north','j','c')
SOFT=1
def through(t):
    """The side back runs straight on into the seat in front of it: its near end is its far end turned over, so no dark end face shows at the joint."""
    E=remap(cell('east_jj',yy,out_from(xx,True,True)),1-yy,xx); w=np.clip((yy-.62)/.14,0,1); w=w*w*(3-2*w)*(1-np.clip((xx-.205)/.04,0,1)); w=w*SOFT; return t*(1-w)+E*w
def crease(t,y): r=t[1][int(y*M)-6:int(y*M)+6].mean(0); r=nd.gaussian_filter1d(r,2); lo,hi=int(.17*M),int(.33*M); return (lo+int(np.argmin(r[lo:hi])))/M
def narrow(t,y0,up):
    """The line between the side back and the seat, brought to where the other seats have it."""
    d=crease(t,y0)-crease(cell('east_jj',yy,out_from(xx,True,True)),.5); print('crease moved %.3f'%d) if __name__=='__main__' else 0
    w=np.where(xx<.24,np.clip((xx-.185)/.045,0,1),np.clip(1-(xx-.24)/.16,0,1)); w=w*w*(3-2*w); v=1-np.clip((yy-.50)/.18,0,1) if up else np.clip((yy-.34)/.18,0,1); return remap(t,yy,xx+d*w*v)
# ---- shared seams
HOLD=.125
step=lambda v,lo,hi:(lambda c:c*c*(3-2*c))(np.clip((v-lo)/(hi-lo),0,1))
def zone(f,bk=()):
    """The back of a couch facing f, and its front outline: what runs straight through every joint. The cushions keep their own round ends."""
    return {'south':(1-step(yy,.30,.35),step(yy,.90,.93)),'north':(step(yy,.44,.49),1-step(yy,.07,.10)),'east':(1-step(xx,.205,.245),step(xx,.90,.93)),'west':(step(xx,.755,.795),1-step(xx,.07,.10))}[f]
def flat(f):
    """Only the outer part of the back, and the front outline."""
    return {'south':(1-step(yy,.12,.19),step(yy,.90,.93)),'north':(step(yy,.57,.65),1-step(yy,.11,.16)),'east':(1-step(xx,.12,.18),step(xx,.90,.93)),'west':(step(xx,.82,.88),1-step(xx,.07,.10))}[f]
def level(t,f,sides,front=True):
    """No nips in the outline at the joints: near a joined side, the back and the outline go on as they are a little further in."""
    b,o=flat(f); w=np.maximum(b,o) if front else b; lo,hi=(HOLD if ('west' if f in('south','north') else 'north') in sides else 0),(1-HOLD if ('east' if f in('south','north') else 'south') in sides else 1)
    r=remap(t,yy,np.clip(xx,lo,hi)) if f in('south','north') else remap(t,np.clip(yy,lo,hi),xx); return t*(1-w)+r*w
def seams():
    a=base('south','j','j'); S=(a+mir(a))/2; a=base('north','j','j'); Nn=(a+mir(a))/2; E=through(base('east','j','j')); S=level(S,'south',('west','east')); Nn=level(Nn,'north',('west','east')); E=level(E,'east',('north','south'))
    k=int(BL*M)+2; line=(E[:,:3].mean(1)+E[:,-3:].mean(1))/2; d=np.arange(k)/k; f=(1-d)**2
    bk=SOFT*(1-np.clip((xx-.205)/.04,0,1)); E=remap(E,np.where(yy<.5,yy+.016*ramp(yy,.10)*bk,yy-.016*ramp(1-yy,.10)*bk),xx); thin=np.clip(1-np.arange(k)/M/.016,0,1)[:,None]; F=f[:,None]*(1-bk[:1])+thin*bk[:1]      # along the side back only a thin crease, as on the long backs
    top=E[:,:k]*(1-F[None])+line[:,None]*F[None]; bot=E[:,-k:]*(1-F[::-1][None])+line[:,None]*F[::-1][None]
    return {'south':S[:,:,:k],'north':Nn[:,:,:k],'top':top,'bot':bot},k

def join(t,f,st,corner):
    """Blend each joined side into the shared seam. Not along the part of a corner that opens into the next seat."""
    t=t.copy(); g=ramp(np.arange(KS)/M,BL)
    for s in st:
        if st[s]!='j': continue
        if s in('west','east'):
            row=f if f in('south','north') else ('south' if 'north' in corner else 'north'); z=SEAM[row]; h=np.ones(M)
            if corner: y=(np.arange(M)+.5)/M; h=1-np.clip((y-.80)/.05,0,1) if row=='south' else np.clip((y-.16)/.05,0,1)
            w=(g[None,:]*h[:,None])[None]
            if s=='west': t[:,:,:KS]=t[:,:,:KS]*(1-w)+z*w
            else: w=w[:,:,::-1]; t[:,:,-KS:]=t[:,:,-KS:]*(1-w)+z[:,:,::-1]*w
        else:
            h=np.ones(M); x=(np.arange(M)+.5)/M
            if corner: h=1-np.clip((x-.86)/.05,0,1)
            if 'east' in corner: h=h[::-1]
            mm=(lambda q:q[:,:,::-1]) if 'east' in corner else (lambda q:q)
            if s=='north': w=(g[:,None]*h[None])[None]; t[:,:KS]=t[:,:KS]*(1-w)+mm(SEAM['top'])*w
            else: w=(g[::-1][:,None]*h[None])[None]; t[:,-KS:]=t[:,-KS:]*(1-w)+mm(SEAM['bot'])*w
    return t
LIP=float(os.environ.get('LIP',.110))                   # how far from the crease each cushion starts to curve down (the owner chose this strength: curves on the cushion side, a slight line between, and a flat back outline)
SHADE=float(os.environ.get('SHADE',.32))                # how dark that curve gets at the crease
def crisp(t,sides,bk):
    """Where two seats meet along a side back: a clean crease as heavy as the painted ones, and a short, clear shade at the end of the seat behind."""
    sm=lambda v:(lambda c:c*c*(3-2*c))(np.clip(v,0,1)); E=base('east','j','j'); dark=E[1][int(.45*M):int(.55*M)].mean(0)[int(.17*M):int(.33*M)].min(); x=1-xx if bk=='east' else xx; t=t.copy(); back=1-sm((x-.195)/.05)
    for s in sides:
        d=yy if s=='north' else 1-yy
        R=.055; qx=abs(x-.118)-(.088-R); qy=LIP+R-d; o=np.where(d<LIP+R,np.hypot(np.maximum(qx,0),np.maximum(qy,0))-R,qx-R)      # how far past the flat top, with rounded corners
        h=np.clip(o/(LIP-.012),0,1); t[1]*=1-SHADE*back*h**1.35*sm((LIP+.06-d)/.05)                                                  # both cushions curve down into the crease, darker and darker
        w=sm((.0130-d)/.008)*(back*.85+(1-back)*.6); t[1]=t[1]*(1-w)+np.minimum(t[1],dark*t[0])*w
    return t
def creases(t,f,sides):
    """The same crease and curve across a long back."""
    sm=lambda v:step(v,0,1); E=base('east','j','j'); dark=E[1][int(.45*M):int(.55*M)].mean(0)[int(.17*M):int(.33*M)].min(); b=zone(f)[0]; t=t.copy()
    for s in sides:
        d=xx if s=='west' else 1-xx; h=np.clip((LIP-d)/(LIP-.012),0,1); lit=np.clip((t[1]/np.maximum(t[0],.05)-.62)/.25,.35,1); t[1]*=1-SHADE*.45*b*lit*h**1.6; w=sm((.0130-d)/.008)*b*.85; t[1]=t[1]*(1-w)+np.minimum(t[1],dark*.95*t[0])*w
    return t
def mix(a,b,t,lo,hi): w=np.clip((t-lo)/(hi-lo),0,1); w=w*w*(3-2*w); return a*(1-w)+b*w
def span(A): i=np.flatnonzero(A>.5); return (i[0]/M,(i[-1]+1)/M)
def align(t,f,st):
    """An end comes from the second painting: bring its edges to where the runs of the first painting have them."""
    r=base(f,'j','j'); k=int(.16*M)
    if f in('south','north'):
        x=k if st['west']=='j' else M-k; a,b=span(r[0][:,M//2]),span(t[0][:,x]); d=xx if st['west']=='j' else 1-xx; w=ramp(d-.10,.40); return remap(t,yy*(1-w)+w*(b[0]+(yy-a[0])*(b[1]-b[0])/(a[1]-a[0])),xx)
    y=k if st['north']=='j' else M-k; a,b=span(r[0][M//2]),span(t[0][y]); d=yy if st['north']=='j' else 1-yy; w=ramp(d-.10,.40); return remap(t,yy,xx*(1-w)+w*(b[0]+(xx-a[0])*(b[1]-b[0])/(a[1]-a[0])))
SEAM,KS=seams()
def straight():
    y=yy[:,:KS]
    e=align(base('north','j','a'),'north',{'east':'j','west':'a'}) if 0 else level(align(base('north','a','j'),'north',{'east':'a','west':'j'}),'north',('west',)); w=np.clip((y-.14)/.08,0,1); SEAM['north']=e[:,:,:KS]*(1-w)+SEAM['north']*w
    e=level(align(base('south','j','a'),'south',{'west':'j','east':'a'}),'south',('west',)); w=np.clip((y-.72)/.08,0,1); SEAM['south']=SEAM['south']*(1-w)+e[:,:,:KS]*w
straight()
def seat(f,cw,ccw,back=''):
    if f=='west': return mir(seat('east',ccw,cw,back))
    st={CW[f]:cw,CCW[f]:ccw}; cor='c' in(cw,ccw); bk=({OPP[f]}|{s for s in st if st[s]=='c'}) if cor else set()
    t=base(f,cw,ccw)
    if t is None:                                       # a corner with an arm, or with a back, on its other side
        if f in('south','north'):
            one=lambda s:(base(f,'c','j') if (f=='south')==(s=='west') else base(f,'j','c')) if st[s]=='c' else None
            def half(s):
                if st[s]=='c': return one(s)
                e=base(f,'a','j') if (f=='south')==(s=='west') else base(f,'j','a')      # an arm that runs on into the next seat
                return remap(e,np.minimum(yy,.62) if f=='south' else np.maximum(yy,.30),xx)
            t=mix(half('west'),half('east'),xx,.44,.56)
        else:
            def half(s):
                if st[s]=='c': return base('east','j','c') if s=='north' else base('east','c','j')
                e=base('east','j','a') if s=='north' else base('east','a','j'); return remap(e,yy,np.minimum(xx,.72))
            t=mix(half('north'),half('south'),yy,.40,.48)
    if not cor and sorted((cw,ccw))==['a','j']: t=align(t,f,st)
    if f=='east' and not cor and sorted((cw,ccw))==['a','j']: t=narrow(t,.35 if ccw=='j' else .7,ccw=='j')
    if (f=='east' and cw=='j' and (not cor or ccw=='c')) or (f=='south' and cw=='c' and ccw=='j'): t=through(t)
    if f=='south' and ccw=='c' and cw=='j': t=mir(through(mir(t)))
    if cor and len(bk)==2 and 'north' in bk and (f=='south' or st['south']=='j'):            # the next seat hides the front of the corner seat too: it ends like any seat in a side run
        m=mir if 'east' in bk else (lambda q:q); E=base('east','j','j'); v=lambda q,lo,hi:(lambda c:c*c*(3-2*c))(np.clip((q-lo)/(hi-lo),0,1)); w=np.clip((.125-LIP)/.083,0,1)*v(yy,.70,.84)*v(xx,.20,.25)*(1-v(xx,.87,.94)); t=m(m(t)*(1-w)+E*w)
    jo=[x for x in st if st[x]=='j']                    # the joined sides, and the backs that run through them
    if not cor: t=level(t,f,jo)
    elif len(bk)==2:
        for b in bk:
            on=[x for x in [f]+jo if (x in('west','east'))==(b in('north','south')) and x not in bk]
            if on: t=level(t,OPP[b],on,False)
    t=join(t,f,st,bk)
    if not cor and f in('east','north'):                # the line between two cushions goes on to the front edge
        t=t.copy(); z=flat(f)[1]; v=t[1]/np.maximum(t[0],.05)
        p=v[:,int(.83*M):int(.87*M)].mean(1) if f=='east' else v[int(.19*M):int(.23*M)].mean(0); k=int(HOLD*M); q=np.ones(M)
        if jo and jo[0] in('north','west') or len(jo)==2: q[:k]=np.minimum(1,p[:k]/p[k])
        if 'south' in jo or 'east' in jo: q[-k:]=np.minimum(1,p[-k:]/p[-k-1])
        q=nd.gaussian_filter1d(q,1,mode='nearest'); t[1]*=1-z*(1-(q[:,None] if f=='east' else q[None]))
    if f=='east': t=crisp(t,[s for s in('north','south') if st[s]=='j'],'west')
    elif cor and len(bk)==2: t=crisp(t,[f],'east' if 'east' in bk else 'west')
    if f in('south','north') and not cor: t=creases(t,f,jo)
    if cor and len(bk)==2:
        b='south' if 'north' in bk else 'north'; t=creases(t,b,[x for x in [f]+jo if x in('west','east') and x not in bk])
    if cor:                                             # the edge that runs on into the seat in front
        pass
    if f=='north' or 'south' in bk:                     # the front edge of a couch seen from behind sits a little higher, so inside corners close
        w=np.clip(1-yy/.32,0,1)
        if cor: w=w*(ramp(1-xx,.35) if 'west' in bk else ramp(xx,.35)) if not ('west' in bk and 'east' in bk) else w*0
        if f=='north':                                  # but not the arms, which already reach the top
            if st['west']=='a': w=w*np.clip((xx-.20)/.06,0,1)
            if st['east']=='a': w=w*np.clip((.80-xx)/.06,0,1)
        t=remap(t,yy+.030*w,xx)
    if back=='b':                                       # back against another back, or a wall
        if f=='south': t=remap(t,np.where(yy<.19,.125+yy/.19*.065,yy),xx); w=ramp(yy,.03)*.35
        elif f=='east': t=remap(t,yy,np.where(xx<.20,.10+xx/.20*.10,xx)); w=ramp(xx,.03)*.35
        else: t=remap(t,np.where(yy<.38,yy,np.where(yy<.80,.38+(yy-.38)/.42*.085,.465+(yy-.80)/.2*.185)),xx); w=ramp(1-yy,.03)*.35
        t[1]*=1-w
    return t
def image(t,corner=None):
    dn=lambda a:a.reshape(CELL,Q,CELL,Q).mean((1,3)); A=np.clip(dn(t[0]),0,1); A=np.where(A>.97,1,np.where(A<.03,0,A)); V=np.clip(dn(t[1]),0,1)/np.maximum(A,.05)*255; V=np.where((V<30)|(A<.9),0,V); V=np.clip(V,0,255)      # the soft rim of the silhouette is all outline
    if corner:                                          # the outline turns the inside corner
        y,x=np.mgrid[0:CELL,0:CELL]+.5; y=CELL-y if corner[0]=='south' else y; x=CELL-x if corner[1]=='east' else x; V=np.where((np.hypot(x,y)<7)|((corner[0]=='north')&(x<6)&(y<12)),0,V)
        for ax,sh in((0,1),(0,-1),(1,1),(1,-1)): V=np.where((np.roll(A,sh,ax)<.5)&(A>.5)&(x<20)&(y<20)&(x>1)&(y>1),0,V)
    return Image.fromarray(np.dstack([V,V,V,A*255]).astype(np.uint8),'RGBA'),Image.fromarray(np.where((V>34)&(A>.5),255,0).astype(np.uint8))
def post(r): a=np.array(r[0]).astype(np.float32); a[...,:3]*=.955; return Image.fromarray(a.astype(np.uint8),'RGBA'),r[1]      # drawn, toned to the painting
def inner(f,cw,ccw):
    if 'c' not in(cw,ccw) or 'j' not in(cw,ccw): return None
    pr={f,CW[f] if cw=='j' else CCW[f]}; return('north' if 'north' in pr else 'south','east' if 'east' in pr else 'west')
if __name__=='__main__':
    import sofa_posts as sofa2
    os.makedirs(OUT,exist_ok=True)
    for f in SIDES:
        for a in 'ajc':
            for b in 'ajc':
                for k in('','b','p'):
                    r=post(sofa2.seat(f,a,b,'p')) if k=='p' else image(seat(f,a,b,k),inner(f,a,b)); r[0].save(f'{OUT}Sectional_{f}_{a}{b}{k}.png'); r[1].save(f'{OUT}Sectional_{f}_{a}{b}{k}_m.png')
