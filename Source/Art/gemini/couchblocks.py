"""Couch layouts for Gemini to paint in the style of its own chair. Flat parts, exact grid."""
import json, numpy as np
from PIL import Image
from scipy import ndimage as nd
from scenes_s import spr, CW, CCW, OPP, V
COL=(116,160,206)
def place(seats,px,at,o,rec):
    al=np.zeros(o.shape[:2]); 
    for (x,y),f in sorted(seats.items(),key=lambda q:q[0][1]):
        g=lambda d:seats.get((x+V[d][0],y+V[d][1])); st=lambda s:'j' if g(s) else ('c' if g(f)==OPP[s] else 'a')
        n=f'Sectional_{f}_{st(CW[f])}{st(CCW[f])}'; im=spr(True,n,COL).resize((px,px),Image.LANCZOS); a=np.array(im).astype(np.float32); X,Y=at[0]+x*px,at[1]+y*px; k=a[...,3:]/255; s=np.s_[Y:Y+px,X:X+px]; o[s]=a[...,:3]*k+o[s]*(1-k); rec.append((n,X,Y,px))
S,N,E,W='south','north','east','west'
def sheet(path,items,px):
    o=np.zeros((1024,1024,3),np.float32); o[:]=(0,255,0); rec=[]
    for seats,at in items: place(seats,px,at,o,rec)
    Image.fromarray(o.clip(0,255).astype(np.uint8)).save(path); return rec
r={}
r['couch-ring']=sheet('blocks/couch-ring-blocks.png',[({(0,0):S,(1,0):S,(2,0):S,(0,1):E,(2,1):W,(0,2):N,(1,2):N,(2,2):N},(62,62))],300)
p=232
r['couch-ends']=sheet('blocks/couch-ends-blocks.png',[({(0,0):S,(1,0):S},(40,40)),({(0,0):N,(1,0):N},(40,330)),({(0,0):E,(0,1):E},(560,40)),({(0,0):S},(40,650)),({(0,0):E},(330,650)),({(0,0):N},(620,650))],p)
json.dump(r,open('blocks/couch-where.json','w')); print({k:[q[0] for q in v] for k,v in r.items()})
a,b=Image.open('blocks/couch-ring-blocks.png'),Image.open('blocks/couch-ends-blocks.png'); o=Image.new('RGB',(2060,1024)); o.paste(a,(0,0)); o.paste(b,(1036,0)); o.save('pictures/b.png')
