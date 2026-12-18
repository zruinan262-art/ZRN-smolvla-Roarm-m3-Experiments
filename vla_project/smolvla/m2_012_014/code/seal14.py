from audit import *
import subprocess
T=Path('../M2-013');U=Path('../M2-014')
def digest(p):
 h=hashlib.sha256()
 with open(p,'rb') as f:
  for b in iter(lambda:f.read(1<<20),b''):h.update(b)
 return h.hexdigest()
def seal(root):
 with (root/'SHA256SUMS').open('w') as f:
  for p in sorted(root.rglob('*')):
   file=p.relative_to(root)
   if file.parts[0]=='cache' or not p.is_file() or p.name=='SHA256SUMS':continue
   h=digest(p)
   if p.name=='expert.safetensors':assert h==read(p.parent/'info.json')['sha']
   print(h,'',str(file),file=f)
if __name__=='__main__':
 import sys
 for name in sys.argv[1:]:
  root=Path('../'+name)
  if root==U:
   vs={}
   for p in (root/'video').glob('*.mp4'):
    obs=json.loads(subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_entries','stream=width,height,r_frame_rate,duration,nb_frames','-of','json',str(p)]))['streams'][0]
    assert obs['width']==1280 and obs['height']==720 and obs['r_frame_rate']=='30/1' and float(obs['duration'])>10
    vs[p.name]=obs
   assert len(vs)==5
   dump(U/'video_check.json',vs)
  seal(root);print(name,'verified')
