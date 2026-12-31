from scenes import *
T=scene(True); z=.62
for n,ids in(('sheet-a',(0,1,4)),('sheet-b',(2,3,5))):
    ims=[T[i][1].convert('RGB') for i in ids]; w,h=int(ims[0].width*z),int(ims[0].height*z)
    o=Image.new('RGB',(w,h*3+40),(20,20,20))
    for i,m in enumerate(ims): o.paste(m.resize((w,h),Image.LANCZOS),(0,i*(h+20)))
    o.save(f'{n}.png',optimize=True); print(o.size)
