"""The same rooms drawn with the mod's current sprites and with the prototypes."""
import os, sys, numpy as np
from PIL import Image
CELL=192; WOOD=(150,107,69); CLOTH=(91,127,166); R=os.environ.get('SLOPKEA','../../..')+'/Textures/Things/Building/Furniture/Slopkea/'
FOLD={'Table':'Table','Desk':'Desk','Planter':'Planter','Rug':'Rug','Bench':'Bench','Divider':'Divider','Sectional':'Sectional','Hutch':'Kitchen','Oven':'Kitchen','Fridge':'Kitchen','WallCab':'Kitchen','Cabinet':'Kitchen','Hob':'Kitchen','Sink':'Kitchen','Shelf':'Shelf','Wardrobe':'Wardrobe','Bookcase':'Bookcase'}
CW={'north':'east','east':'south','south':'west','west':'north'}; CCW={v:k for k,v in CW.items()}; OPP={'north':'south','south':'north','east':'west','west':'east'}
V={'north':(0,-1),'south':(0,1),'east':(1,0),'west':(-1,0)}; BIT={'north':1,'east':2,'south':4,'west':8}
def spr(new,name,col):
    k=name.split('_')[0]
    if new:
        p=('sofa2/' if name.startswith('Sectional') else 'proto/')+name; mp=p+'_m.png'
        if not os.path.exists(p+'.png'): pass
    else:
        if name.startswith('Swing'): p=R+'Swing/Slopkea_'+name; mp=p+'m.png'
        elif name.startswith('Rocker'): p=R+'RockingChair/Slopkea_'+name.replace('Rocker','RockingChair'); mp=p+'m.png'
        elif k=='Bookcase': _,f_,j_=name.split('_'); p=R+f'Bookcase/Slopkea_Bookcase_{j_}_{f_}'; mp=p+'m.png'
        else: p=R+FOLD[k]+'/Slopkea_'+name; mp=p+'_m.png'
    im=Image.open(p+'.png').convert('RGBA'); a=np.array(im).astype(np.float32); m=1.
    if os.path.exists(mp): m=np.array(Image.open(mp).convert('RGB').resize(im.size)).astype(np.float32)[...,:1]/255
    a[...,:3]*=np.array(col)/255.*m+(1-m); return Image.fromarray(a.clip(0,255).astype(np.uint8),'RGBA')
class Room:
    def __init__(s,w,h,new,bg=(112,106,90)):
        s.new=new; s.w,s.h=w,h; yy,xx=np.mgrid[0:h*CELL,0:w*CELL]; b=np.ones((h*CELL,w*CELL,3))*np.array(bg); b[(yy%(CELL//2)<2)|((xx+(yy//(CELL//2)%2)*CELL)%(CELL*2)<2)]*=.9
        s.im=Image.fromarray(np.dstack([b,np.full(b.shape[:2],255)]).astype(np.uint8),'RGBA')
    def at(s,im,x,y):
        x,y=int(round(x*CELL)),int(round(y*CELL)); c=Image.new('RGBA',s.im.size); c.paste(im,(x,y)); s.im.alpha_composite(c)
    def shape(s,k,cells,col):
        C=set(cells)
        for x,y in sorted(C,key=lambda q:q[1]):
            i=sum(b for d,b in BIT.items() if (x+V[d][0],y+V[d][1]) in C); c=0
            for (ns,ew),b in {('north','east'):1,('south','east'):2,('south','west'):4,('north','west'):8}.items():
                if i&BIT[ns] and i&BIT[ew] and (x+V[ew][0],y+V[ns][1]) not in C: c|=b
            n=f'{k}_{i}' if k=='Divider' else f'{k}_{i}'+(f'_{c}' if c or k=='Rug' else ''); s.at(spr(s.new,n,col),x,y)
    def run(s,k,f,x,y,n,col,kinds=None):
        dx,dy=(1,0) if f in('north','south') else (0,1)
        for i in range(n):
            st={('west' if dx else 'north'):'j' if i else 'o',('east' if dx else 'south'):'j' if i<n-1 else 'o'}
            s.at(spr(s.new,f'{kinds[i] if kinds else k}_{f}_{st[CW[f]]}{st[CCW[f]]}',col),x+dx*i,y+dy*i)
    def sofa(s,seats,col):
        for (x,y),f in sorted(seats.items(),key=lambda q:q[0][1]):
            def st(d):
                q=(x+V[d][0],y+V[d][1]); g=seats.get(q)
                if g==f: return 'j'
                if g==d and False: return 'j'
                fr=(x+V[f][0],y+V[f][1]); h=seats.get(fr)
                if h==OPP[d]: return 'c'              # the seat in front looks away from this side: the back turns the corner
                if g is not None and g!=f: return 'j'
                return 'a'
            s.at(spr(s.new,f'Sectional_{f}_{st(CW[f])}{st(CCW[f])}',col),x,y)
def scene(new):
    out=[]
    r=Room(9,5,new)                                                    # living room
    r.shape('Rug',[(x,y) for x in range(2,5) for y in range(2,4)],(120,60,60)); r.sofa({(1,1):'south',(2,1):'south',(3,1):'south',(4,1):'south',(1,2):'east',(1,3):'east'},CLOTH); r.sofa({(3,4):'north',(4,4):'north'},CLOTH); r.sofa({(6,1):'south',(7,1):'south'},CLOTH); r.sofa({(6,3):'east'},CLOTH); r.sofa({(7,3):'west'},CLOTH); r.sofa({(8,1):'west',(8,2):'west'} if False else {},CLOTH); out.append(('Sofa and rug',r.im))
    r=Room(9,5,new)                                                    # swings
    for i,k in enumerate(('Daybed','Rattan','Platform')):
        for f,x,y in(('south',.2+i*3,1),('north',.2+i*3,3.4)):
            s_=spr(new,f'Swing{k}_{f}',WOOD if k=='Daybed' else CLOTH); r.at(s_,x-.2,y+1-s_.height/CELL)
        s_=spr(new,f'Swing{k}_east',WOOD if k=='Daybed' else CLOTH); r.at(s_,2.0+i*3-(s_.width/CELL-1)/2,2.9-s_.height/CELL)
    out.append(('Hanging swings',r.im))
    r=Room(9,5,new)                                                    # dining and office
    r.shape('Table',[(0,1),(1,1),(2,1)],WOOD); r.run('Bench','south',0,0,3,WOOD); r.run('Bench','north',0,2,3,WOOD); r.shape('Table',[(4,0),(4,1),(4,2),(5,2),(6,2)],WOOD); r.run('Bench','east',5,0,2,WOOD); r.shape('Desk',[(0,3),(1,3)],WOOD); r.shape('Desk',[(3,3),(3,4),(4,4)],WOOD); r.shape('Desk',[(8,0)],WOOD); r.shape('Table',[(8,2)],WOOD); r.run('Bench','south',6,4,1,WOOD); r.run('Bench','east',8,3,2,WOOD); out.append(('Table, desk and bench',r.im))
    r=Room(9,5,new)                                                    # planters, dividers
    r.shape('Planter',[(0,0),(1,0),(2,0)],WOOD); r.shape('Planter',[(0,2),(0,3),(1,3)],WOOD); r.shape('Planter',[(2,2)],WOOD); r.shape('Divider',[(4,1),(5,1),(6,1),(4,2),(4,3)],WOOD); r.shape('Divider',[(6,3),(7,3)],WOOD); r.shape('Divider',[(8,0),(8,1)],WOOD); r.shape('Rug',[(6,4),(7,4)] if False else [(8,3)],CLOTH); out.append(('Planter and room divider',r.im))
    r=Room(9,5,new)                                                    # kitchen
    r.run('','south',0,0,9,WOOD,['Fridge','Cabinet','Sink','Cabinet','Oven','Hutch','Cabinet','Hob','Cabinet']); r.run('','east',0,2,3,WOOD,['Hutch','Oven','Fridge']); r.run('','west',2,2,3,WOOD,['Cabinet','Hob','Sink'])
    r.run('','south',4,2,4,WOOD,['Cabinet','Sink','Hob','Cabinet']); r.run('WallCab','south',4,2,4,WOOD); r.run('','north',4,4,5,WOOD,['Hutch','Oven','Fridge','Cabinet','Hob']); out.append(('Kitchen',r.im))
    r=Room(9,5,new)                                                    # storage and chairs
    r.run('Wardrobe','south',0,0,3,WOOD); r.run('Shelf','south',3.2,0,3,WOOD); r.run('Bookcase','south',6.4,0,2,WOOD); r.run('Wardrobe','north',0,1.3,2,WOOD); r.run('Shelf','north',3.2,1.3,2,WOOD); r.run('Bookcase','north',6.4,1.3,2,WOOD)
    for i,f in enumerate(('south','east','north','west')): r.at(spr(new,f'RockerWood_{f}',WOOD),i*1.1,2.7); r.at(spr(new,f'RockerCloth_{f}',CLOTH),i*1.1+4.6,2.7)
    r.run('Wardrobe','east',0,3.9,1,WOOD); r.run('Shelf','east',1.5,3.9,1,WOOD); r.run('Bookcase','east',3,3.9,1,WOOD); out.append(('Storage and rocking chairs',r.im))
    return out
if __name__=='__main__':
    O,Nw=scene(False),scene(True)
    for i,((t,a),(_,b)) in enumerate(zip(O,Nw)):
        s=.5; z=lambda im:im.convert('RGB').resize((int(im.width*s),int(im.height*s)),Image.LANCZOS)
        o=Image.new('RGB',(z(a).width*2+20,z(a).height),(20,20,20)); o.paste(z(a),(0,0)); o.paste(z(b),(z(a).width+20,0)); o.save(f'/tmp/rev/s{i}.png')
