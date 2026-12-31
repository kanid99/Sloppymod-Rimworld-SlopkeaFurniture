from PIL import ImageDraw, ImageFont
import scenes as A, scenes_s as B
from scenes import CLOTH, CELL, Image, np
F=lambda s:ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',s)
def room(M,new):
    r=M.Room(9,6,new); S=lambda n,x,y:r.at(M.spr(new,'Sectional_'+n,CLOTH),x,y)
    r.sofa({(0,0):'south',(1,0):'south',(2,0):'south',(0,1):'east',(0,2):'east'},CLOTH); r.sofa({(5,0):'west',(5,1):'west',(5,2):'west'},CLOTH); r.sofa({(0,4):'north',(1,4):'north',(2,4):'north'},CLOTH); r.sofa({(4,4):'south',(5,4):'south'},CLOTH)
    for f,x,y in(('south',7,0),('east',7,1.5),('west',7,3),('north',7,4.5)): S(f+'_aa',x,y)
    return r.im.convert('RGB').resize((1080,720),Image.LANCZOS)
o=Image.new('RGB',(1080,1810),(28,28,30)); d=ImageDraw.Draw(o)
d.text((16,8),'Now in the mod',font=F(26),fill=(210,210,210)); o.paste(room(A,False),(0,46)); d.text((16,778),'Softer style (prototype)',font=F(26),fill=(255,214,120)); o.paste(room(B,True),(0,816))
d.text((16,1546),"Gemini's painted chair, for reference",font=F(24),fill=(210,210,210)); r=B.Room(9,2,True)
for i,f in enumerate(('south','east','north','west')):
    a=np.array(Image.open(f'blocks/chair_{f}.png')).astype(np.float32); m=np.array(Image.open(f'blocks/chair_{f}_m.png').convert('RGB')).astype(np.float32)[...,:1]/255; a[...,:3]*=np.array(CLOTH)/255.*m+(1-m); r.at(Image.fromarray(a.clip(0,255).astype(np.uint8),'RGBA'),.6+i*2.2,.35)
o.paste(r.im.convert('RGB').resize((1080,240),Image.LANCZOS).crop((0,0,1080,220)),(0,1584)); o.save('pictures/slopkea-softer-couch.png',optimize=True)
