from carry import *
paper=dict(standard,x=13.1,t=.5,sheet=True,split=True)
if __name__=='__main__':
 many([dict(paper,name='paper'+str(i),hz=h,K=k,x=x) for i,(h,k,x) in enumerate([(240,12000,13.1),(480,12000,13.1),(240,8000,13.1),(240,12000,13.2),(480,12000,13.2),(240,8000,13.2)])])
