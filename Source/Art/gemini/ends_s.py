from scenes_s import *
r=Room(12,7,True); r.new=True
def S(n,x,y): r.at(spr(True,'Sectional_'+n,CLOTH),x,y)
r.sofa({(0,0):'south',(1,0):'south',(2,0):'south'},CLOTH); r.sofa({(0,2):'north',(1,2):'north',(2,2):'north'},CLOTH)
r.sofa({(4,0):'east',(4,1):'east',(4,2):'east'},CLOTH); r.sofa({(6,0):'west',(6,1):'west',(6,2):'west'},CLOTH)
for f,x,y in(('south',8,0),('north',8,2),('east',10,0),('west',10,2)): S(f+'_aa',x,y)
r.sofa({(0,4):'south',(1,4):'south',(2,4):'south',(0,5):'east',(0,6):'east'},CLOTH)
S('west_aj',7,4);S('west_jj',7,5);S('north_jj',5,6);S('north_aj',4,6) if 0 else S('north_ja',4,6);S('north_jj',6,6);S('north_cj',7,6)
S('south_jab',9,4);S('south_ajb',10,4);S('west_ac',11,4);S('east_ca',9,6);S('south_ca',10.2,5.6)
r.im.convert('RGB').resize((1536,896),Image.LANCZOS).save('pictures/e.png')
