from core14 import *
from model_core import MASK,CAM1
from PIL import Image
from protocol import _rgb_with_roi
from m3s.camera.roi import RawROI
B=Path('../M2-015');b=model();restore(b,1000)
s=read(U/'language.json')['approach'];i=s['slot'];ep='EP-000038'
ref=np.load('cache/'+ep+'.npy')[read('cache/'+ep+'.json')[str(i)][0]]
r=lines(R/ep/'sync.jsonl')[i];raw=(R/ep/r['camera']['image']).read_bytes()
res={};old=_rgb_with_roi(raw,RawROI((1920,1080),(560,4,1328,1055)))
assert np.array_equal(_rgb_with_roi(raw,RawROI((1920,1080),(144,4,1328,1055))),ref)
def export(key,img):
 batch=batch_of(b,img,s['q'],task=g['tasks']['01']['language']);imgs,_=b.policy.prepare_images(batch);assert len(imgs)==1
 t=imgs[0][0];rgb=((t+1)*127.5).round().clamp(0,255).byte().permute(1,2,0).numpy()
 Image.fromarray(rgb).save(B/(key+'.png'))
 res[key]=dict(shape=list(t.shape),lo=t.min().item(),hi=t.max().item(),sha=hashlib.sha256(t.numpy().tobytes()).hexdigest())
export('old',old);export('current',ref);export('simulation',np.array(Image.open(U/'visual/sim000.png')))
for sp in splits:
 d=Data(sp);idx=d.ids[len(d.ids)//2];y=d.rows[idx];x=d.sample(idx)[0]
 assert hashlib.sha256(x.tobytes()).hexdigest()==y['rgb_sha256']
 export(sp,x);res[sp].update(ep=y['episode'],slot=y['slot'])
dump(B/'visual.json',res);print(res)
trace=[];seen=[]
def hook(module,inputs,out):
 seen.append((inputs[0].clone(),hashlib.sha256(out.detach().cpu().numpy().tobytes()).hexdigest()))
handle=b.policy.model.vlm_with_expert.get_vlm_model().text_model.get_input_embeddings().register_forward_hook(hook)
for k in tasks+['01']:
 z=batch_of(b,ref,s['q'],task=g['tasks'][k]['language']);seen.clear()
 p,h=predict(b,z,7014)
 ids=z[TOKENS];mask=z[MASK].bool()
 item=dict(key=k,language=g['tasks'][k]['language'],ids=ids[mask].tolist(),shape=list(ids.shape),embedded=[sig for v,sig in seen if torch.equal(ids,v)],maxdiff=float(np.max(abs(p-np.array(s['pred'][0][int(k)-1])))),seed_hash=h)
 print(item);trace.append(item);dump(B/'tokens.json',trace)
handle.remove()
assert len({tuple(t['ids']) for t in trace})==6 and len({tuple(t['embedded']) for t in trace})==6 and trace[0]==trace[-1] and max(t['maxdiff'] for t in trace)<1e-5
