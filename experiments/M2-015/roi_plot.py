from data15 import *
from PIL import Image,ImageDraw,ImageFont
import io
font=Path('/mnt/c/Windows/Fonts/msyh.ttc').read_bytes()
def f(sz):return ImageFont.truetype(io.BytesIO(font),sz)
view=Image.new('RGB',(1600,1250),'#edf3f5');d=ImageDraw.Draw(view)
d.rectangle((0,0,1600,96),fill='#153247');d.text((34,20),'M2-015    /    模型输入核对    ·    RGB  512 × 512',fill='white',font=f(38))
for ix,(key,label) in enumerate(zip(['old0','current0','simulation','train','validation','test'],['历史框复算 · EP38 首帧','实际采集框 · EP38 首帧','闭环起点 · 同一初态','ABC 训练','D 验证','E 分析'])):
 r,c=divmod(ix,3);x=28+c*524;y=115+r*562
 v=read(B/'visual.json').get(key,{})
 if 'ep'in v:label+='  ·  EP'+v['ep'][-2:]+' #'+str(v['slot'])
 d.text((x,y),label,fill='#163349',font=f(26))
 im=Image.open(B/(key+'.png'));view.paste(im,(x,y+42))
view.save(B/'ROI.png')
