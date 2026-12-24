from matrix import *
from modelrun import bridge
def runextra():
 q=np.array(read('../M2-018/simulation/challenge/01-01/score.json')['initial']['q'])
 s=Sim('sameStart',**drive,q=q,mode='D_oracle')
 bridge(s);s.finish()
 many([dict(formal,name='half'+str(i),mu=u,hz=480,pt=formal['pt']+[x,y,0]) for i,(u,x,y) in enumerate([(.6,-3,1),(.8,0,0),(.8,-3,1),(.8,2,-3)])])
if __name__=='__main__':runextra()
