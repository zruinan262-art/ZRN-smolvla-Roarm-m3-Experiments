from audit import *
from PIL import Image
from protocol import _rgb_with_roi
from m3s.camera.roi import RawROI
from types import SimpleNamespace
import torch
from lerobot.policies.smolvla.modeling_smolvla import SmolVLAPolicy
B=Path('../M2-015')
config=read(Path(read('../M2-013/config.json')['base'])/'config.json')
p=SimpleNamespace(config=SimpleNamespace(resize_imgs_with_padding=config['resize_imgs_with_padding'],image_features={'cam':1},empty_cameras=0))
def convert(raw,left):
 x=_rgb_with_roi(raw,RawROI((1920,1080),(left,4,1328,1055)))
 t=torch.from_numpy(x).permute(2,0,1)[None].float()/255
 a=SmolVLAPolicy.prepare_images(p,{'cam':t})[0][0][0]
 return ((a+1)*127.5).round().byte().permute(1,2,0).numpy()
ep=R/'EP-000038';r=lines(ep/'sync.jsonl')
for left,label in [(144,'current'),(560,'old')]:
 for i in [244,0]:
  a=convert((ep/r[i]['camera']['image']).read_bytes(),left)
  if i:assert np.array_equal(a,np.array(Image.open(B/(label+'.png'))))
  else:Image.fromarray(a).save(B/(label+'0.png'))
print('initial image matched pipeline')
