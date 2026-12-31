"""Sprites for the swings and rocking chairs, cut from the painted-over layouts."""
import json, os, numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as nd
from cutout import cut, CELL, CLOTH, WOOD
from overlay import sil
W=json.load(open('blocks/where.json')); OUT='blocks/new/'; os.makedirs(OUT,exist_ok=True); CREAM=np.array((236,226,204)); ROPE=np.array((205,168,114))
def measure():
    for n,names in(('swings',['daybed front','daybed back','rattan front','rattan back','platform front','platform back','daybed right','rattan right','platform right']),('rockers',['rocker front','rocker right','rocker back','glider front','glider right','glider back'])):
        A,B=sil(f'blocks/{n}-blocks.png'),sil(f'blocks/{n}-painted.jpg'); px=172 if n=='swings' else 330
        for q,(x0,y0,x1,y1) in zip(names,W[n]):
            s=np.s_[max(0,y0-8):y1+8,max(0,x0-8):x1+8]; a,b=A[s],B[s]; e=lambda m:m&~nd.binary_erosion(m); d=np.concatenate([nd.distance_transform_edt(~e(a))[e(b)],nd.distance_transform_edt(~e(b))[e(a)]])/px*100
            print(f'{q:15} overlap {100*(a&b).sum()/(a|b).sum():.1f}%  typical {np.median(d):.1f}%  worst {d.max():.1f}% of a tile')
def piece(n,b,k,mode,close=False):
    S=sil(f'blocks/{n}-painted.jpg'); x0,y0,x1,y1=b; q=np.argwhere(S[y0-10:y1+10,x0-14:x1+14]); a,c=q.min(0)+(y0-10,x0-14),q.max(0)+(y0-10,x0-14); bb=(int(a[1])-3,int(a[0])-3,int(c[1])+4,int(c[0])+4)
    sp,mk=cut(f'blocks/{n}-painted.jpg',bb,(),max(bb[2]-bb[0],bb[3]-bb[1])*k,ring=6,mode=mode,close=close); return sp,mk,bb
def daybed(sp,mk,bb,side):
    a=np.array(Image.open('blocks/swings-painted.jpg').convert('RGB').crop(bb).resize(sp.size,Image.LANCZOS)).astype(np.float32); hi=a.max(2); sat=(hi-a.min(2))/np.maximum(hi,1); g=np.array(sp).astype(np.float32); A=g[...,3]>8; dark=g[...,:3].max(2)<45; green=a[...,1]-np.maximum(a[...,0],a[...,2])>12
    cr=nd.binary_dilation(nd.binary_opening((hi>105)&(sat<.30)&~green,iterations=2),iterations=2)&(sat<.44)&(hi>70); X=np.arange(hi.shape[1])/hi.shape[1]; edge=((X<.09)|(X>.91)) if not side else ((X<.22)|(X>.78))
    rope=(hi>125)&(sat>.30)&(sat<.50)&~cr&edge[None]; rope=nd.binary_closing(nd.binary_opening(rope,iterations=1),iterations=2)&~cr
    lum=(a*[.3,.59,.11]).sum(2); wood=A&~cr&~rope&~green&~dark; kv=np.clip(nd.median_filter(lum,3)/np.percentile(lum[wood],88)*238,60,250); i=nd.distance_transform_edt(~wood&~(hi<75),return_distances=False,return_indices=True); kv=kv[i[0],i[1]]
    out=np.where((A&~dark)[...,None],kv[...,None],g[...,:3]); q=cr&~dark; out[q]=(CREAM*np.clip(lum/222,.55,1.05)[...,None])[q]; q2=rope&~dark; out[q2]=(ROPE*np.clip(lum/172,.6,1.08)[...,None])[q2]; out[green&A&~dark]=84
    g[...,:3]=out; mm=np.where(q|q2|dark,0,255).astype(np.uint8); return Image.fromarray(g.clip(0,255).astype(np.uint8),'RGBA'),Image.fromarray(mm)
def put(name,sp,mk,size,foot,mid=None):
    o=Image.new('RGBA',(size,size)); m=Image.new('L',(size,size)); at=(int(round((mid if mid is not None else size/2)-sp.width/2)),foot-sp.height); o.paste(sp,at); m.paste(mk,at); o.save(OUT+name+'.png'); m.save(OUT+name+'_m.png'); return o,m
def flip(name,o,m): o.transpose(0).save(OUT+name+'.png'); m.transpose(0).save(OUT+name+'_m.png')
def run():
    k=CELL/172
    for j,n in enumerate(('Daybed','Rattan','Platform')):
        for f,b in(('south',W['swings'][2*j]),('north',W['swings'][2*j+1]),('east',W['swings'][6+j])):
            sp,mk,bb=piece('swings',b,k,'wood' if n=='Daybed' else 'cloth',n=='Daybed')
            if n=='Daybed': sp,mk=daybed(sp,mk,bb,f=='east')
            else:
                g=np.array(sp).astype(np.float32); q=np.array(mk)<128; g[...,:3][q]*=np.array((1.32,1.40,1.42) if n=='Rattan' else (1.08,1.08,1.08)); sp=Image.fromarray(g.clip(0,255).astype(np.uint8),'RGBA')
            r=put(f'Swing{n}_{f}',sp,mk,2*CELL,2*CELL-6)
            if f=='east': flip(f'Swing{n}_west',*r)
    k=CELL/330*.93
    for j,n in enumerate(('RockerWood','RockerCloth')):
        for f,b in zip(('south','east','north'),W['rockers'][3*j:3*j+3]):
            sp,mk,_=piece('rockers',b,k,'wood' if n=='RockerWood' else 'cloth')
            if n=='RockerWood': mk=Image.new('L',sp.size,255)
            r=put(f'{n}_{f}',sp,mk,CELL,CELL-4-(8 if f=='north' else 0))
            if f=='east': flip(f'{n}_west',*r)
if __name__=='__main__':
    measure(); run()
    from scenes import Room, spr
    F=lambda s:ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',s)
    def new(name,col):
        a=np.array(Image.open(OUT+name+'.png')).astype(np.float32); m=np.array(Image.open(OUT+name+'_m.png').convert('RGB')).astype(np.float32)[...,:1]/255; a[...,:3]*=np.array(col)/255.*m+(1-m); return Image.fromarray(a.clip(0,255).astype(np.uint8),'RGBA')
    def sw(get):
        r=Room(9,6.2 if 0 else 6,True)
        for i,n in enumerate(('Daybed','Rattan','Platform')):
            c=WOOD if n=='Daybed' else CLOTH
            for f,y in(('south',1.75),('north',3.5)): im=get(f'Swing{n}_{f}',c); r.at(im,i*3+.02,y-im.height/CELL)
            for f,x in(('east',0),('west',1.2)): im=get(f'Swing{n}_{f}',c); r.at(im,i*3+x-.5,5.85-im.height/CELL)
        return r.im.convert('RGB')
    def ro(get):
        r=Room(9,1.2 and 1,True)
        for i,f in enumerate(('south','east','north','west')): r.at(get(f'RockerWood_{f}',WOOD),i*1.1+.05,0); r.at(get(f'RockerCloth_{f}',CLOTH),i*1.1+4.6,0)
        return r.im.convert('RGB')
    old=lambda n,c:spr(False,n,c); o=Image.new('RGB',(1080,1950),(28,28,30)); d=ImageDraw.Draw(o); y=10
    for t,fn in(('Swings',sw),('Rocking chairs',ro)):
        for l,g,c in(('now in the mod',old,(210,210,210)),('painted over blocks (prototype)',new,(255,214,120))):
            d.text((16,y),f'{t}: {l}',font=F(25),fill=c); im=fn(g); im=im.resize((1080,int(im.height*1080/im.width)),Image.LANCZOS); o.paste(im,(0,y+38)); y+=im.height+50
    o.crop((0,0,1080,y)).save('pictures/slopkea-swings-rockers-blocks.png',optimize=True)
