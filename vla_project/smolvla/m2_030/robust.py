from padtest import *
best=dict(paper,pt=origin+[0,8,0],gain=.12)
if __name__=='__main__':
 many([dict(best,name='robust'+str(i),pt=best['pt']+[x,y,0],seed=i) for i,(x,y) in enumerate([(0,0)]*3+[(-4,1),(3,-2),(0,5),(2,-9)])]+[dict(best,name='transfer'+str(i),mu=u) for i,u in enumerate(mus) if u!=1.])
