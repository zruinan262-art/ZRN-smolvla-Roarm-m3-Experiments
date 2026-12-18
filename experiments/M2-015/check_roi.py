from data15 import *
import cv2
result={}
for f in ['old0','current0','simulation']:
 x=cv2.cvtColor(cv2.imread(str(B/(f+'.png'))),cv2.COLOR_BGR2HSV)
 hue,sat,val=cv2.split(x)
 mask=np.uint8(((hue<10)|(hue>165))&(sat>100)&(val>80))
 _,_,s,c=cv2.connectedComponentsWithStats(mask)
 j=1+s[1:,-1].argmax()
 result[f]=dict(center=c[j].tolist(),pixels=int(s[j,-1]))
result['offset_px']=float(np.linalg.norm(np.subtract(result['current0']['center'],result['simulation']['center'])))
dump(B/'red_hint.json',result)
print(result)
