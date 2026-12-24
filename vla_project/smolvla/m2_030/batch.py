from arm30 import *
def job(params):
 if (runs/(params['name']+'.json')).exists():return
 s=Sim(**params);s.pick();s.finish()
def batch(jobs):
 with Pool(5) as pool:pool.map(job,jobs,chunksize=1)
mus=[-1,.4,.6,.8,1.,1.2,1.5,2.]
if __name__=='__main__':
 batch([dict(name='dry'+str(i),mu=u,solo=True) for i,u in enumerate(mus)])
