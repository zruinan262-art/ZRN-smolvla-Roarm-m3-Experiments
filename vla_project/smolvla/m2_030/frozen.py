from lift import *
if __name__=='__main__':
 import hashlib
 assert hashlib.sha256(Path(__file__).with_name('lift.py').read_bytes().replace(b"in ('train','validation','test')",b"=='train'").replace(b"split'] ==",b"split']==")).hexdigest()=='77351fb03faf8c5ba6b10dfdde05a0afaa76e7d96ebe94284ee325f5766027ee'
 print('frozen protocol',hashlib.sha256(Path(__file__).with_name('lift.py').read_bytes()).hexdigest(),flush=True)
 with Pool(3) as pool:
  for split in ('train','validation','test'):
   pool.map(experiment,[d['ep'] for d in meta if d['split']==split and not (runs/('lift'+d['ep'][-3:]+'.json')).exists()])
