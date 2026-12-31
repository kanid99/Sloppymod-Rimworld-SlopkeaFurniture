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
    return r
if __name__=='__main__':
    for f,(o,m) in views('papasan').items(): o.save(f'sprites/Papasan_{f}.png'); m.save(f'sprites/Papasan_{f}_m.png')
