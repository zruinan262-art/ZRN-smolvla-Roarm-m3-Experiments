from robust import *
drive=dict(best,motor=True)
if __name__=='__main__':
 many([dict(drive,name='motor'+str(i),hz=h,pt=drive['pt']+[x,y,0],seed=i) for i,(h,x,y) in enumerate([(240,0,0)]*4+[(480,0,0),(240,-4,1),(240,3,-2),(240,0,5),(240,2,-9)])])
 batch([dict(drive,name='bench'+str(i),solo=True,mu=u) for i,u in enumerate(mus)])
