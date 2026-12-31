"""Prototype sprites from the Gemini pictures. Chairs are cut out; storage is redrawn on exact tiles from the picture's proportions."""
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage as nd
CELL=192; OUT='sprites/'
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
        wd=~cl
        if (wd&m&~black).any(): kw=grey/np.percentile(grey[wd&m&~black],90); out[wd]=(kw[...,None]*np.array(WOOD))[wd]
    out[black]=0; mask[black]=0
    al=m.astype(np.float32)
    down=lambda v: v[:h//up*up,:w//up*up].reshape(h//up,up,w//up,up,*v.shape[2:]).mean((1,3))
    A=down(al); C=down(out*al[...,None])/np.maximum(A,1e-3)[...,None]; M=down(mask*al)/np.maximum(A,1e-3)
    sp=Image.fromarray(np.dstack([C,A*255]).clip(0,255).astype(np.uint8),'RGBA'); mk=Image.fromarray((M*255).astype(np.uint8))
    return sp,mk
def place(sp,mk,bottom):
    o=Image.new('RGBA',(CELL,CELL)); k=Image.new('L',(CELL,CELL)); x=(CELL-sp.width)//2; y=bottom-sp.height
    o.paste(sp,(x,y)); k.paste(mk,(x,y)); return o,k
