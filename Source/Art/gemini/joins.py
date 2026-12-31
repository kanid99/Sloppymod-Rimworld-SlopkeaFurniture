"""Joins: along every shared edge, how different are the two touching rows of pixels? (worst step in brightness, in 0-255)"""
import random, numpy as np
from scenes import *
random.seed(3); C2=CELL
def step(a,b,ax):
    A=np.array(a).astype(int); B=np.array(b).astype(int)
    p,q=(A[:,-1],B[:,0]) if ax=='x' else (A[-1],B[0]); p2=(A[:,-3] if ax=='x' else A[-3]); own=np.abs(p2-p).max(1)
    d=np.abs(p-q).max(1); return d-own
for k in('Table','Desk','Planter','Rug','Divider'):
    worst=[]; 
    for _ in range(12):
        cells={(0,0)}
        while len(cells)<9:
            x,y=random.choice(sorted(cells)); d=random.choice(list(V)); cells.add((x+V[d][0],y+V[d][1]))
        def nm(x,y):
            i=sum(b for d,b in BIT.items() if (x+V[d][0],y+V[d][1]) in cells); c=0
            for (ns,ew),b in {('north','east'):1,('south','east'):2,('south','west'):4,('north','west'):8}.items():
                if i&BIT[ns] and i&BIT[ew] and (x+V[ew][0],y+V[ns][1]) not in cells: c|=b
            return f'{k}_{i}' if k=='Divider' else f'{k}_{i}'+(f'_{c}' if c or k=='Rug' else '')
        for x,y in cells:
            for d,ax in(('east','x'),('south','y')):
                q=(x+V[d][0],y+V[d][1])
                if q in cells:
                    s=step(Image.open(f'proto/{nm(x,y)}.png'),Image.open(f'proto/{nm(*q)}.png'),ax); worst.append((int((s>3).sum()),int(s.max()),nm(x,y),nm(*q),d))
    worst.sort(reverse=True); print(k,len(worst),'joins; worst:',worst[:3])
