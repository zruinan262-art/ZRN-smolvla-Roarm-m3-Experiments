"""Round-six training components. Inputs are arrays supplied by the caller."""
import torch
from torch import nn
import torch.nn.functional as F
import numpy as np
import cv2

class WristResidual(nn.Module):
 def __init__(self):
  super().__init__()
  self.res=nn.Sequential(nn.LayerNorm(640),nn.Linear(640,64),nn.GELU(),nn.Linear(64,320))
  nn.init.zeros_(self.res[-1].weight);nn.init.zeros_(self.res[-1].bias)
  self.head=nn.Sequential(nn.LayerNorm(320),nn.Linear(320,16),nn.GELU(),nn.Flatten(),nn.Linear(1024,3))
 def forward(self,t,aux=True):
  # Frozen, FP32 B,L,K/V,H,S,D. Second 8x8 tile, raster order.
  assert t.shape[1:]==(16,2,5,177,64) and not t.requires_grad
  v=t[:,:,1,:,64:128].transpose(2,3).flatten(3)
  h=self.res(torch.cat((v[:,3],v[:,10]),-1))
  z=t.clone()
  z[:,:,1,:,64:128]=z[:,:,1,:,64:128]+h.reshape(-1,64,5,64).transpose(1,2)[:,None]
  return z,self.head(v[:,10]+h) if aux else None
def losses(pred,labels):
 g=torch.from_numpy(labels);p=g[:,3].bool();v=g[:,4].bool()
 return (F.smooth_l1_loss(pred[p,:2],g[p,:2],reduction='sum')/p.sum().clamp_min(1),
 F.binary_cross_entropy_with_logits(pred[v,2],g[v,2],reduction='sum')/v.sum().clamp_min(1))
def stages(d):
 p=d['stage'].copy().astype('U14');a=np.degrees(d['a']-d['q'][:,None]);j=a[:,-1,5]
 p[np.max(abs(a),axis=(1,2))<=1]='still'
 p[(j>1)&np.isin(p,['prepare','approach','alignment'])]='open'
 p[(p=='close')&(j>=-1)]='transition'
 p[(p=='release')&(j<=1)]='transition'
 return p
def label(x):
 # fixed dark inner edge near padded pixel 98,92
 v=x.max(2)
 f=v[87:101,78:96]
 ref=(f<86).mean()>.55 and (v[66:78,80:95]>100).mean()>.45
 h,s,b=cv2.split(cv2.cvtColor(x,cv2.COLOR_RGB2HSV))
 mask=(((h<=10)|(h>=170))&(s>105)&(b>90)).astype('uint8')
 mask=cv2.morphologyEx(mask,cv2.MORPH_OPEN,np.ones((3,3),np.uint8))
 cs=sorted(cv2.findContours(mask,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)[0],key=cv2.contourArea,reverse=True)
 if not cs or cv2.contourArea(cs[0])<18:return [np.nan,np.nan,0,False,True,.8,ref]
 c=cs[0];area=cv2.contourArea(c);(u,v),r=cv2.minEnclosingCircle(c);x0,y,w,t=cv2.boundingRect(c)
 fill=area/(np.pi*r*r);circ=4*np.pi*area/cv2.arcLength(c,True)**2
 good=area>380 and r<74 and fill>.74 and circ>.59 and x0>2 and y>58 and y+t<198 and x0+w<254 and min(w,t)>.78*max(w,t) and ref
 vis=area>380 and fill>.32 and min(w,t)>=15
 return [(u-98)/256 if good else np.nan,(v-92)/256 if good else np.nan,1 if vis else -1,good,vis,min(fill,circ) if vis else 0,ref]


def joint_loss(action_loss, prediction, labels):
    """Apply masked position and visibility losses to the action objective."""
    position, visibility = losses(prediction, labels)
    return action_loss + 0.1 * position + 0.02 * visibility


def sample_order(phase, current_q):
    """Indices for the two full passes, with additional key-stage exposure."""
    rng = np.random.default_rng(8039)
    weights = dict(open=5, approach=0.4, alignment=4, close=6, lift=3, release=4)
    prob = np.array([weights.get(s, 0.0) for s in phase], dtype=float)
    prob[(phase == "approach") & (current_q[:, 5] < 0.65)] = 0
    n = len(phase)
    extra = 4 * round(n * 1.1 / 4) - n
    for _ in range(2):
        supplement = rng.choice(n, extra, p=prob / prob.sum())
        yield rng.permutation(np.r_[np.arange(n), supplement]).reshape(-1, 4)
