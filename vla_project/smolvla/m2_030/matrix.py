from skin import *
formal=dict(cfg,x=12.9,t=.3)
if __name__=='__main__':
 jobs=[dict(formal,name=f'friction{i}_{j}',mu=u,pt=formal['pt']+[x,y,0],seed=j) for i,u in enumerate(mus) for j,(x,y) in enumerate([(0,0),(-3,1),(2,-3)]) if not (i==4 and j==0)]
 jobs += [dict(formal,name='check'+str(i),seed=i+1,pt=formal['pt']+[x,y,0]) for i,(x,y) in enumerate([(0,0)]*3+[(0,-8),(0,5),(2,-10),(-10,0)])]
 jobs += [dict(formal,name='material'+str(i),K=k,D=d,t=t) for i,(k,d,t) in enumerate([(12000,10,.1),(12000,10,.5),(8000,10,.3),(23000,10,.3),(12000,5,.3),(12000,20,.3)])]
 jobs += [dict(formal,name='mass'+str(i),mass=m) for i,m in enumerate([.015,.035])]
 many(jobs)
