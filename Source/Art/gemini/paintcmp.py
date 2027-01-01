from PIL import ImageDraw, ImageFont
from scenes_p import *
import scenes_p as P
F=lambda s:ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',s); S,N_,E_,W_='south','north','east','west'
def room(new):
    r=Room(9,7,new)
    def lay(seats,ox,oy):
        for (x,y),f in sorted(seats.items(),key=lambda q:q[0][1]):
            g=lambda d:seats.get((x+V[d][0],y+V[d][1])); st=lambda s:'j' if g(s) else ('c' if g(f)==OPP[s] else 'a'); b=g(OPP[f]); k='' if b is None else ('b' if b==OPP[f] else ('p' if b!=f else ''))
            r.at(spr(new,f'Sectional_{f}_{st(CW[f])}{st(CCW[f])}{k}',CLOTH),x+ox,y+oy)
    lay({(0,0):S,(1,0):S,(2,0):S,(3,0):S,(0,1):E_,(0,2):E_},0,0); lay({(0,0):N_,(1,0):N_,(2,0):N_},0,3.5); lay({(0,0):W_,(0,1):W_,(0,2):W_},3,3.5) if 0 else None
    lay({(0,0):W_,(0,1):W_,(0,2):N_,(-1,2):N_,(-2,2):N_},6.2,0.9); lay({(0,0):N_,(1,0):N_,(0,1):S,(1,1):S},4.2,4.5); lay({(0,0):S,(1,0):S,(2,0):S},0,5.5)
    for f,x,y in((S,7.7,0),(E_,7.7,1.5),(W_,7.7,3),(N_,7.7,4.5)): lay({(0,0):f},x,y)
    lay({(0,0):S,(0,1):E_},2,1.4) if 0 else None
    return r.im.convert('RGB').resize((1080,840),Image.LANCZOS)
o=Image.new('RGB',(1080,1780),(28,28,30)); d=ImageDraw.Draw(o)
d.text((16,8),'Now in the mod',font=F(26),fill=(210,210,210)); o.paste(room(False),(0,46)); d.text((16,898),"Painted by Gemini, cut into tiles",font=F(26),fill=(255,214,120)); o.paste(room(True),(0,936)); o.save('pictures/slopkea-painted-couch.png',optimize=True)
