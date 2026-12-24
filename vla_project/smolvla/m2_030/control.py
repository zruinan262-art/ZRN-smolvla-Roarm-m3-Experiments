from padtest import *
if __name__=='__main__':
 many([dict(paper,name='gain'+str(i),pt=origin+[0,y,0],gain=g,hz=h) for i,(y,g,h) in enumerate([(8,.12,240),(8,.24,240),(8,.12,480),(8,.24,480),(0,.12,240),(0,.24,240)])])
