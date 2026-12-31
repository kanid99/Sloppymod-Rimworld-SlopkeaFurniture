import sys; sys.argv=['x']
src=open('proto.py').read().split("sheet('/tmp/rev/p1.png'")[0].split("def tint(p,col")[1]
exec("import numpy as np\nfrom PIL import Image\nCELL=192;OUT='proto/';WOOD=(150,107,69);CLOTH=(91,127,166)\ndef tint(p,col"+src.split("def sheet(")[0])
F=['south','east','north','west']; BG=(112,106,90,255)
o=Image.new('RGBA',(CELL*8+100,CELL*4+60),BG)
for i,f in enumerate(F):
    for j,(k,c,m) in enumerate((('RockerWood',WOOD,None),('RockerCloth',CLOTH,1))):
        im=tint(f'{k}_{f}',c,f'{k}_{f}_m' if m else None).resize((CELL*2,CELL*2),Image.LANCZOS); o.alpha_composite(im,(20+i*(CELL*2+20),20+j*(CELL*2+20)))
o.convert('RGB').save('chairs-round2.png')
CW={'north':'east','east':'south','south':'west','west':'north'}; CCW={v:k for k,v in CW.items()}
o=Image.new('RGBA',(CELL*8+60,int(CELL*3.6)),BG)
for r,k in enumerate(('Wardrobe','Shelf','Bookcase')):
    y=int(20+r*CELL*1.18); x=20
    for f in('south','north'):
        for i in range(3):
            st={'west':'j' if i else 'o','east':'j' if i<2 else 'o'}; o.alpha_composite(tint(f'{k}_{f}_{st[CW[f]]}{st[CCW[f]]}',WOOD),(x+i*CELL,y))
        x+=int(3.12*CELL)
for r,k in enumerate(('Wardrobe',)):
    for i in range(3):
        st={'north':'j' if i else 'o','south':'j' if i<2 else 'o'}; f='east'; o.alpha_composite(tint(f'{k}_{f}_{st[CW[f]]}{st[CCW[f]]}',WOOD),(int(20+6.25*CELL),20+i*CELL))
o.convert('RGB').save('storage-round2.png'); print(o.size)
