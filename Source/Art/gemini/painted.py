"""Sprites from the painted-over block layouts, all views at one scale and standing on the same ground."""
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from cutout import cut, CELL, CLOTH, WOOD
from overlay import sil, V
from scipy import ndimage as nd
RAT=(205,158,104)
def views(n,mode='cloth'):
    k=CELL*1.08/480; S=sil(f'blocks/{n}-painted.jpg'); out={}
    for v,x,y in V:
        q=np.argwhere(S[max(0,y-26):y+486,max(0,x-20):x+486]); y0,x0=q.min(0)+(max(0,y-26),max(0,x-20)); y1,x1=q.max(0)+(max(0,y-26),max(0,x-20))
        b=(int(x0)-3,int(y0)-3,int(x1)+4,int(y1)+4); sp,mk=cut(f'blocks/{n}-painted.jpg',b,(),max(b[2]-b[0],b[3]-b[1])*k,ring=6,mode='cloth')
        if n=='papasan':
            a=np.array(sp).astype(np.float32); w=np.array(mk)<128; a[...,:3][w]*=np.array(RAT)/np.array(WOOD); sp=Image.fromarray(a.clip(0,255).astype(np.uint8),'RGBA')
        out[v]=(sp,mk,((b[0]+b[2])/2-x-240)*k,(b[3]-y)*k)          # sideways from the middle, and where its foot is
    low=max(o[3] for o in out.values()); hi=max(o[0].height+(low-o[3]) for o in out.values()); base=CELL-max(1,(CELL-hi)//2); print(n,'tallest',hi)
    r={}
    for v,f in(('front','south'),('facing right','east'),('back','north')):
        sp,mk,dx,foot=out[v]; o=Image.new('RGBA',(CELL,CELL)); m=Image.new('L',(CELL,CELL)); at=(int(round(CELL/2+dx-sp.width/2)) if n!='chair' or f!='east' else (CELL-sp.width)//2,int(round(base-(low-foot)-sp.height)))
        o.paste(sp,at); m.paste(mk,at); r[f]=(o,m)
    r['west']=tuple(i.transpose(0) for i in r['east'])
    for f,(o,m) in r.items(): o.save(f'blocks/{n}_{f}.png'); m.save(f'blocks/{n}_{f}_m.png')
    return r
def tint(o,m,col):
    a=np.array(o).astype(np.float32); m=np.array(m.convert('RGB')).astype(np.float32)[...,:1]/255; a[...,:3]*=np.array(col)/255.*m+(1-m); return Image.fromarray(a.clip(0,255).astype(np.uint8),'RGBA')
if __name__=='__main__':
    from scenes import Room, spr
    import os; R=os.environ.get('SLOPKEA','../../..')+'/Textures/Things/Building/Furniture/Slopkea/'
    F=lambda s:ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',s)
    new={n:views(n) for n in('chair','papasan')}; fs=('south','east','north','west')
    def row(get,s):
        r=Room(5,1,True).im; 
        for i,f in enumerate(fs): r.alpha_composite(get(f),(int((.12+i*1.25)*CELL),0))
        return r.convert('RGB').resize((int(r.width*s),int(r.height*s)),Image.LANCZOS)
    old=lambda n:(lambda f: spr(False,f'Sectional_{f}_aa',CLOTH) if n=='chair' else tint(Image.open(R+f'Papasan/Slopkea_Papasan_{f}.png').convert('RGBA').resize((CELL,CELL)),Image.open(R+f'Papasan/Slopkea_Papasan_{f}m.png').resize((CELL,CELL)),CLOTH))
    o=Image.new('RGB',(1080,1190),(28,28,30)); d=ImageDraw.Draw(o); y=14; s=1040/(5*CELL)
    for n,t in(('chair','Single couch chair'),('papasan','Papasan chair')):
        d.text((20,y),t,font=F(30),fill=(255,214,120)); y+=48
        for l,g in(('Now in the mod',old(n)),('Painted over the blocks',lambda f,n=n:tint(*new[n][f],CLOTH))):
            d.text((20,y),l,font=F(21),fill=(225,225,225)); y+=30; im=row(g,s); o.paste(im,(20,y)); y+=im.height+16
        y+=18
    o.crop((0,0,1080,y)).save('pictures/slopkea-painted-blocks.png',optimize=True)
