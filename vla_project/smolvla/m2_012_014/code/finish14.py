from eval14 import *
if not (U/'sim-full.json').exists():
 from extend import b
else:b=model()
best=read(U/'selection.json')['best']
e=Data('test')
group(b,e,e.ids,'E',sorted({0,best,1000}))
