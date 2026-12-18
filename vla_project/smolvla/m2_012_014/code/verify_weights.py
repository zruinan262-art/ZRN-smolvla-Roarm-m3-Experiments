from audit import *
import struct
def payload(p):
 with open(p,'rb') as f:
  n=struct.unpack('<Q',f.read(8))[0];d=json.loads(f.read(n));d.pop('__metadata__',None);h=hashlib.sha256()
  for buf in iter(lambda:f.read(4194304),b''):h.update(buf)
  return d,h.hexdigest()
a,x=payload('../M2-008/checkpoints/step-000/expert.safetensors')
b,y=payload('../M2-013/checkpoints/step-0000/expert.safetensors')
assert a==b and x==y
dump('../M2-013/base_equivalence.json',dict(tensors=len(a),payload_sha256=x,compared='M2-008 step-000 vs M2-013 step-0000',same=True))
print(len(a),x)
