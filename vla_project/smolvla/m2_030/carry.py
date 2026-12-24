from repeat import *
def test(opt):
 if (runs/(opt['name']+'.json')).exists():return
 s=Sim(**opt);s.pick(carry=True);s.finish()
def many(opts):
 with Pool(5) as pool:pool.map(test,opts,chunksize=1)
if __name__=='__main__':
 many([dict(standard,name='basket'+str(i),hz=h,x=x) for i,(h,x) in enumerate([(240,12.6),(480,12.6),(240,12.4),(480,12.4),(960,12.4)])])
