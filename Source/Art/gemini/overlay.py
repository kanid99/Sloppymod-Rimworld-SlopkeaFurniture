"""How far did the painter move the edges? Compares silhouettes, view by view."""
import numpy as np
from PIL import Image
from scipy import ndimage as nd
def sil(p):
    a=np.array(Image.open(p).convert('RGB').resize((1024,1024),Image.LANCZOS)).astype(int); g=a[...,1]-np.maximum(a[...,0],a[...,2]); return nd.binary_fill_holes(nd.binary_opening(g<90,iterations=2))
V=(('front',26,26),('facing right',518,26),('back',26,518))
if __name__=='__main__':
    for n in('chair','papasan'):
        A,B=sil(f'blocks/{n}-blocks.png'),sil(f'blocks/{n}-painted.jpg')
        for v,x,y in V:
            s=np.s_[max(0,y-26):y+486,max(0,x-20):x+486]; a,b=A[s],B[s]; edge=lambda m:m&~nd.binary_erosion(m); da=nd.distance_transform_edt(~edge(a)); db=nd.distance_transform_edt(~edge(b)); d=np.concatenate([da[edge(b)],db[edge(a)]])/480*1.08*100
            print(f'{n:8}{v:13} overlap {100*(a&b).sum()/(a|b).sum():.1f}%  edges moved: typical {np.median(d):.1f}% of a tile, worst {d.max():.1f}%')
