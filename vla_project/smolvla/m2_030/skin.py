from motor import *
# 只给两块薄片的朝球面覆纸。其余部件，包括薄片背后的原爪，保持原始组合。
def build_skin():
 out=Z/'skin';out.mkdir(exist_ok=True)
 s=(Z/'motor/contact.cpp').read_text().replace('if(!inner)return false;', 'if(!inner || grip->getUserIndex2()!=2)return false;')
 s=s.replace('auto m=link(init+16*id);','if(sheet)b->setUserIndex2(2);auto m=link(init+16*id);')
 s=s.replace('->getUserIndex2())o[53]','->getUserIndex2()==1)o[53]')
 (out/'contact.cpp').write_text(s)
 subprocess.run(['g++','-O3','-fPIC','-shared','-I/usr/include/bullet',str(out/'contact.cpp'),'-o',str(out/'contact.so'),'-lBulletDynamics','-lBulletCollision','-lLinearMath'],check=True)
cfg=dict(drive,skin=True)
if __name__=='__main__':
 build_skin()
 many([dict(cfg,name='skin'+str(i),t=t,x=x,hz=h) for i,(t,x,h) in enumerate([(.5,13.1,240),(.3,12.9,240),(.1,12.7,240),(.5,13.1,480),(.3,12.9,480)])])
