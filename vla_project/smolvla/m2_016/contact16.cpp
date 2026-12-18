// Offline Bullet scene only. Units are metres, kilograms, seconds.
#include <btBulletDynamicsCommon.h>
#include <vector>
#include <memory>
#include <cmath>
using namespace std;
using V=btVector3;
using T=btTransform;
struct Hit:btCollisionWorld::ContactResultCallback {
 float depth=0;
 btScalar addSingleResult(btManifoldPoint& pt,const btCollisionObjectWrapper*,int,int,const btCollisionObjectWrapper*,int,int) override {
  depth=max(depth,-pt.getDistance());return 0;
 }
};
struct Table {
 btDefaultCollisionConfiguration config;
 btCollisionDispatcher dispatcher{&config};
 btDbvtBroadphase bp;
 btSequentialImpulseConstraintSolver solver;
 btDiscreteDynamicsWorld w{&dispatcher,&bp,&solver,&config};
 vector<unique_ptr<btCollisionShape>> shapes;
 vector<unique_ptr<btDefaultMotionState>> states;
 vector<unique_ptr<btRigidBody>> bodies;
 vector<int> links;
 vector<btRigidBody*> arm;
 btRigidBody *ball[3];
 Table(){w.setGravity(V(0,0,-9.81));w.getSolverInfo().m_numIterations=30;}
 ~Table(){for(auto& b:bodies)w.removeRigidBody(b.get());}
 btRigidBody* add(btCollisionShape* s,V pos,float mass,int id,bool kine=false){
  shapes.emplace_back(s);states.emplace_back(new btDefaultMotionState(T(btQuaternion::getIdentity(),pos)));
  V inertia(0,0,0);if(mass)s->calculateLocalInertia(mass,inertia);
  bodies.emplace_back(new btRigidBody(mass,states.back().get(),s,inertia));
  auto b=bodies.back().get();b->setUserIndex(id);b->setFriction(kine?.85:.6);
  if(kine){b->setCollisionFlags(b->getCollisionFlags()|btCollisionObject::CF_KINEMATIC_OBJECT);arm.push_back(b);links.push_back(id);}
  b->setActivationState(DISABLE_DEACTIVATION);
  w.addRigidBody(b);return b;
 }
 void box(V p,V dim,int id){add(new btBoxShape(dim*.5),p,0,id);}
};
static T link(const double* a){
 return T(btMatrix3x3(a[0],a[1],a[2],a[4],a[5],a[6],a[8],a[9],a[10]),V(a[3],a[7],a[11]));
}
extern "C" Table* create(const double *s,const double *b){
 auto t=new Table;
 t->box(V(.2375,-.020,-.014),V(.565,.800,.028),8);
 for(int i=0;i<2;i++){
  auto o=V(b[i*3],b[i*3+1],0);
  t->box(o+V(0,0,.002),V(.115,.136,.004),9+i);
  for(int sign:{1,-1}){
   t->box(o+V(.057*sign,0,.025),V(.005,.136,.05),9+i);
   t->box(o+V(0,.066*sign,.025),V(.116,.005,.05),9+i);
  }
 }
 for(int i=0;i<3;i++){
  auto a=t->ball[i]=t->add(new btSphereShape(.022),V(s[3*i],s[3*i+1],s[3*i+2]),.025,11+i);
  a->setRollingFriction(.003);a->setSpinningFriction(.002);a->setRestitution(.08);
  a->setCcdMotionThreshold(.005);a->setCcdSweptSphereRadius(.020);
 }
 return t;
}
extern "C" void destroy(Table*t){delete t;}
extern "C" void hull(Table*t,int id,const double *x,int n,const double *init){
 auto s=new btConvexHullShape;
 for(int j=0;j<n;j++)s->addPoint(V(x[3*j],x[3*j+1],x[3*j+2]),false);
 s->setMargin(.0001);s->recalcLocalAabb();s->optimizeConvexHull();
 auto b=t->add(s,V(0,0,0),0,id,true);auto m=link(init+16*id);
 b->getMotionState()->setWorldTransform(m);b->setWorldTransform(m);b->setInterpolationWorldTransform(m);
}
extern "C" int tick(Table*t,const double*m,double*o){
 vector<T> prev;int reject=0;
 for(auto a:t->arm){prev.push_back(a->getWorldTransform());a->setWorldTransform(link(m+16*a->getUserIndex()));}
 auto collision=[&](btRigidBody* a,btRigidBody* b){
  V la,ua,lb,ub;a->getAabb(la,ua);b->getAabb(lb,ub);
  if(!TestAabbAgainstAabb2(la,ua,lb,ub))return 0.f;
  Hit hit;t->w.contactPairTest(a,b,hit);return hit.depth;
 };
 o[24]=0;o[25]=0;o[26]=0;
 for(auto a:t->arm){
  int id=a->getUserIndex();if(id<2)continue;
  for(auto& b:t->bodies){
   int k=b->getUserIndex();if(k>=11||(k<8&&k>=id-1))continue;
   float depth=collision(a,b.get());
   if(depth<=.00015f)continue;
   if(k<8){
    auto ma=a->getWorldTransform(),mb=b->getWorldTransform();
    a->setWorldTransform(a->getInterpolationWorldTransform());b->setWorldTransform(b->getInterpolationWorldTransform());
    float prior=collision(a,b.get());a->setWorldTransform(ma);b->setWorldTransform(mb);
    o[24]=max(o[24],double(prior));o[25]=max(o[25],double(depth));
    if(prior>0 && depth<=prior+1e-6f)continue;
   }
   reject|=k==8?1:k>=9?2:4;
  }
 }
 for(int i=0;i<(int)t->arm.size();i++){
  auto a=t->arm[i];T next=reject?prev[i]:a->getWorldTransform();
  a->setWorldTransform(prev[i]);a->getMotionState()->setWorldTransform(next);
 }
 t->w.stepSimulation(1.f/120,1,1.f/120);
 for(int i=0;i<3;i++){
  auto a=t->ball[i];auto v=a->getWorldTransform().getOrigin();
  for(int j=0;j<3;j++){o[8*i+j]=v[j];o[8*i+3+j]=a->getLinearVelocity()[j];}
  o[8*i+6]=o[8*i+7]=0;
 }
 for(int i=0;i<t->dispatcher.getNumManifolds();i++){
  auto man=t->dispatcher.getManifoldByIndexInternal(i);
  int a=man->getBody0()->getUserIndex(),b=man->getBody1()->getUserIndex();
  if(a<b)swap(a,b);if(a<11)continue;
  if(b>=7){
   for(int j=0;j<man->getNumContacts();j++)o[26]=max(o[26],-double(man->getContactPoint(j).getDistance()));
   continue;
  }
  double *x=o+8*(a-11);
  for(int j=0;j<man->getNumContacts();j++){
   auto &p=man->getContactPoint(j);
   if(p.getDistance()<=0){x[6]=(int(x[6])|(1<<b));x[7]=max(x[7],-double(p.getDistance()));}
  }
 }
 return reject;
}
