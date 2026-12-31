from scenes import *
from PIL import ImageDraw, ImageFont
F=lambda s:ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',s)
def r1(n): r=Room(7,2,n); r.shape('Rug',[(0,0),(1,0),(2,0),(0,1),(1,1),(2,1)],(120,60,60)); r.shape('Rug',[(4,0),(5,0),(6,0),(4,1)],CLOTH); return r
def r2(n): r=Room(7,2,n); r.shape('Desk',[(0,0),(1,0),(2,0)],WOOD); r.shape('Desk',[(4,0),(4,1),(5,1),(6,1)],WOOD); return r
def r3(n): r=Room(7,2,n); r.shape('Planter',[(0,0),(1,0),(2,0)],WOOD); r.shape('Planter',[(4,0),(4,1),(5,1)],WOOD); return r
def r4(n): r=Room(7,2,n); r.shape('Divider',[(0,0),(1,0),(2,0)],WOOD); r.shape('Divider',[(4,0),(4,1)],WOOD); r.shape('Divider',[(5,0),(6,0),(6,1)],WOOD); return r
def r5(n): r=Room(7,2,n); r.run('Wardrobe','south',0,0,3,WOOD); r.run('Wardrobe','south',4,0,1,WOOD); return r
o=Image.new('RGB',(1080,1010),(28,28,30)); d=ImageDraw.Draw(o); d.text((20,12),'Now in the mod',font=F(26),fill=(210,210,210)); d.text((555,12),"With Gemini's fixes",font=F(26),fill=(255,214,120)); y=54
for t,f in(('Rug',r1),('Desk',r2),('Planter',r3),('Room divider',r4),('Wardrobe',r5)):
    d.text((20,y),t,font=F(20),fill=(235,235,235)); y+=28
    for x,n in((20,False),(555,True)):
        im=f(n).im.convert('RGB'); im=im.crop((0,0,im.width,im.height if t!='Wardrobe' else CELL)); im=im.resize((505,int(im.height*505/im.width)),Image.LANCZOS); o.paste(im,(x,y))
    y+=im.height+12
o.crop((0,0,1080,y)).save('pictures/slopkea-gemini-fixes.png',optimize=True); print(y)
