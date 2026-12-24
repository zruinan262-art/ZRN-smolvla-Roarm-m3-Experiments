from batch import *
if __name__=='__main__':
 batch([dict(name='two'+str(i),mu=u,solo=True) for i,u in enumerate(mus)]+[dict(name='comp'+str(i),mu=u,solo=True,K=12000,force=1.6,x=12.6) for i,u in enumerate(mus)])
