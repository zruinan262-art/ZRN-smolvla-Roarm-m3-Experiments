static bool paper(btManifoldPoint& p,const btCollisionObjectWrapper* A,int,int,const btCollisionObjectWrapper* B,int,int){
 auto a=A->getCollisionObject(),b=B->getCollisionObject();
 bool first=a->getUserIndex()==11;
 auto grip=first?b:a;
 if(!first && b->getUserIndex()!=11)return false;
 int id=grip->getUserIndex();
 if(id!=5 && id!=6)return false;
 auto m=grip->getWorldTransform();
 V x=m.invXform(first?p.getPositionWorldOnB():p.getPositionWorldOnA());
 V n=m.getBasis().transpose()*(p.m_normalWorldOnB*(first?1:-1));
 bool inner=id==5?(x.z()>.079 && x.x()>-.012 && n.x()>.8):(x.x()>.022 && x.y()<-.004 && n.y()<-.8);
 if(!inner)return false;
 if(pad>=0)p.m_combinedFriction=pad;
 if(stiffness>0){
 p.m_contactPointFlags|=BT_CONTACT_FLAG_CONTACT_STIFFNESS_DAMPING;
 p.m_combinedContactStiffness1=stiffness;
 p.m_combinedContactDamping1=damping;
 }
 return true;
}
