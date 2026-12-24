from pathlib import Path
import subprocess
out=Path('../M2-030')
s=Path('measured/cache/r22.5.cpp').read_text()
s=s.replace('struct Table {','''static double stiffness,damping,pad;static bool basket;
extern "C" void extra(double k,double d,double f,int box){stiffness=k;damping=d;pad=f;basket=box;}
struct Table {''').replace('for(int i=0;i<1;i++){','if(basket)for(int i=0;i<1;i++){',1)
s=s.replace('auto m=link(init+16*id);','''auto m=link(init+16*id);
 if(id>=5)b->setCollisionFlags(b->getCollisionFlags()|btCollisionObject::CF_CUSTOM_MATERIAL_CALLBACK);''')
s=s.replace('if(b>=7){','''if(b>=7){
   for(int j=0;j<man->getNumContacts();j++)if(man->getContactPoint(j).getDistance()<=0)o[45]|=0;'''.replace('o[45]|=0','o[45]=int(o[45])|(1<<b)'))
s=s.replace('o[z]+=p.getAppliedImpulse()*hz;', '''o[z]+=p.getAppliedImpulse()*hz;
      V n=p.m_normalWorldOnB*(man->getBody0()->getUserIndex()==11?1:-1);
      V force=n*p.getAppliedImpulse()*hz;
      for(int k=0;k<3;k++)o[46+3*(b-5)+k]+=force[k];
      if(b==6){auto g=link(m+96);o[52]+=(p.getPositionWorldOnB()-g.getOrigin()).cross(-force).dot(g.getBasis().getColumn(2));}''')
s=s.replace('if(b==5||b==6){','''if(b==5||b==6){
      if(b==5 && (man->getBody0()->getUserIndex()==5?man->getBody0():man->getBody1())==t->arm[t->arm.size()-(t->arm.back()->getUserIndex()==6 && t->arm[t->arm.size()-2]->getUserIndex()==6?4:3)])o[53]=1;''')
s=s.replace('extern "C" void extra',Path(__file__).with_name('material.h').read_text()+'\nextern "C" void extra').replace('basket=box;', 'basket=box;gContactAddedCallback=paper;')
s=s.replace('o[45]=int(o[45])|(1<<b)','{o[45]=int(o[45])|(1<<b);o[56]=man->getContactPoint(j).m_combinedFriction;}').replace('o[z]+=p.getAppliedImpulse()', 'o[54+b-5]=p.m_combinedFriction;o[z]+=p.getAppliedImpulse()')
s=s.replace('m_numIterations=it;', 'm_numIterations=it;w.getSolverInfo().m_solverMode |= SOLVER_USE_2_FRICTION_DIRECTIONS | SOLVER_DISABLE_VELOCITY_DEPENDENT_FRICTION_DIRECTION;')
s=s.replace('auto s=new btConvexHullShape;', 'bool sheet=n==-8;if(sheet)n=8;auto s=new btConvexHullShape;')
s=s.replace("auto b=t->add(s,V(0,0,0),0,id,true);","""btCollisionShape* shape=s;
 if(sheet){
  auto lo=t->points.back()[0],hi=lo;for(auto p:t->points.back()){lo.setMin(p);hi.setMax(p);}
  auto skin=new btBoxShape((hi-lo)*.5);auto piece=new btCompoundShape();
  piece->addChildShape(T(btQuaternion::getIdentity(),(hi+lo)*.5),skin);
  t->shapes.emplace_back(s);t->shapes.emplace_back(skin);shape=piece;
 }
 auto b=t->add(shape,V(0,0,0),0,id,true);b->setUserIndex2(id==5 && t->points.back()[0].z()<.072);""")
s=s[:s.index('      if(b==5 && (man')] + '      if(b==5 && (man->getBody0()->getUserIndex()==5?man->getBody0():man->getBody1())->getUserIndex2())o[53]=1;\n'+s[s.index('      int z=30'):]
(out/'contact.cpp').write_text(s)
subprocess.run(['g++','-O3','-fPIC','-shared','-I/usr/include/bullet',str(out/'contact.cpp'),'-o',str(out/'contact.so'),'-lBulletDynamics','-lBulletCollision','-lLinearMath'],check=True)
