from batch import *
standard=dict(mu=1.,K=12000,force=1.6,x=12.6,basket=True)
if __name__=='__main__':
 batch([dict(standard,name='repeat'+str(i),pt=origin+[x,y,0],seed=i) for i,(x,y) in enumerate([(0,0),(0,0),(0,0),(-3,1),(2,-3),(4,4)])]+[dict(standard,name='layer'+str(int(t*10))+'k'+str(k),split=True,x=12.6+t,t=t,K=k,solo=True) for t in [0,.1,.3,.5] for k in [12000,23000]])
