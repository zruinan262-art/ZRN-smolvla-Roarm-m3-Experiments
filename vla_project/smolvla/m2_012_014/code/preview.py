from eval14 import *
import struct,gc,ctypes
step=100;d=ck(step);fp=d/'expert.safetensors'
assert digestfile(fp)==read(d/'info.json')['sha']
b=model();torch.set_num_threads(2);gc.collect();ctypes.CDLL(None).malloc_trim(0)
with fp.open('rb') as f,torch.no_grad():
 meta=json.loads(f.read(struct.unpack('<Q',f.read(8))[0]));base=f.tell()
 for name,v in expert(b).items():
  info=meta[name];assert info['dtype']=='F32' and list(v.shape)==info['shape'] and v.is_contiguous()
  f.seek(base+info['data_offsets'][0]);a=v.detach().numpy()
  assert f.readinto(a)==a.nbytes
r,x,m,l=raw('EP-000031');y,t=infer(b,x[m['0'][0]],r[0]['state']['q'],l);np.savez(U/'preview-100.npz',pred=[y],times=[t],slots=[0],seed=seed)
