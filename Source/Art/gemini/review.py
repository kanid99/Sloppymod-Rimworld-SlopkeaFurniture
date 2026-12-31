from scenes import *
from PIL import ImageDraw, ImageFont
import glob
fp=[p for p in glob.glob('/usr/share/fonts/**/*.ttf',recursive=True) if 'Bold' in p and ('DejaVuSans-' in p or 'LiberationSans-' in p)][0]
F=lambda s:ImageFont.truetype(fp,s); O,Nw=scene(False),scene(True); order=[0,1,4,2,3,5]; s=.42; w,h=int(9*CELL*s),int(5*CELL*s)
o=Image.new('RGB',(2*w+60,90+len(order)*(h+70)),(28,28,30)); d=ImageDraw.Draw(o)
d.text((20,28),'Now in the mod',font=F(34),fill=(200,200,200)); d.text((w+40,28),'Prototype',font=F(34),fill=(255,210,120))
for r,i in enumerate(order):
    y=90+r*(h+70); d.text((20,y+8),O[i][0],font=F(28),fill=(235,235,235))
    for x,im in((20,O[i][1]),(w+40,Nw[i][1])): o.paste(im.convert('RGB').resize((w,h),Image.LANCZOS),(x,y+48))
o.save('slopkea-prototype-review.png',optimize=True); print(o.size)
