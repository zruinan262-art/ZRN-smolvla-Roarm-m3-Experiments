from matrix import *
if __name__=='__main__':
 batch([dict(standard,name='firstFine',hz=480),dict(standard,name='soloFine',solo=True,hz=480)]+[dict(standard,name='soloRepeat'+str(i),solo=True,seed=i+10) for i in range(3)]+[dict(drive,name='benchFine',hz=480,solo=True)])
