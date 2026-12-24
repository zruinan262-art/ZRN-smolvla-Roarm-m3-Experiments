from pathlib import Path
import subprocess
out=Path('../M2-030')
s=(out/'contact.cpp').read_text()
s=s.replace('V force=n*p.getAppliedImpulse()*hz;',"""V force=n*p.getAppliedImpulse()*hz;
      V tangent=(p.m_lateralFrictionDir1*p.m_appliedImpulseLateral1+p.m_lateralFrictionDir2*p.m_appliedImpulseLateral2)*hz*(man->getBody0()->getUserIndex()==11?1:-1);
      V point=(man->getBody0()->getUserIndex()==11?p.getPositionWorldOnB():p.getPositionWorldOnA());
      for(int l=1;l<=b;l++){
        auto a=link(m+16*l);
        o[56+l]+=(point-a.getOrigin()).cross(-force-tangent).dot(a.getBasis().getColumn(2));
      }
      for(int l=0;l<3;l++)o[63+l]+=force[l]+tangent[l];""")
(out/'motor/contact.cpp').write_text(s)
subprocess.run(['g++','-O3','-fPIC','-shared','-I/usr/include/bullet',str(out/'motor/contact.cpp'),'-o',str(out/'motor/contact.so'),'-lBulletDynamics','-lBulletCollision','-lLinearMath'],check=True)
