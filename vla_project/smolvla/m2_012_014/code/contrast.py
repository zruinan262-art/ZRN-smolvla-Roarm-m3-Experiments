from world import *
lang=read(U/'language.json')
src=np.load('cache/EP-000038.npy',mmap_mode='r');ix=read('cache/EP-000038.json')
out={}
for k,v in lang.items():
 slot=v['slot'];im=src[ix[str(slot)][0]]
 cv2.imwrite(str(U/'visual'/(k+'.png')),cv2.cvtColor(im,cv2.COLOR_RGB2BGR))
 a=np.array(v['pred']);start=c.tcp(v['q'])*1000
 pts=np.array([c.tcp(q) for q in a.reshape(-1,6)]).reshape(*a.shape[:-1],3)*1000
 out[k]=dict(slot=slot,start=start.tolist(),seeds=v['seeds'],y=(pts[:,:,:,1]-start[1]).round(3).tolist())
(U/'contrast.js').write_text('const contrasts='+json.dumps(out)+';')
