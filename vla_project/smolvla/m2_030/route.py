from carry import *
if __name__=='__main__':
 many([dict(standard,name='route'+str(i),pt=origin+[0,y,0],t=t,split=True,x=12.6+t,hz=h) for i,(y,t,h) in enumerate([(0,.3,240),(5,.3,240),(12,.3,240),(5,0,240),(0,.3,480),(8,.3,480)])])
