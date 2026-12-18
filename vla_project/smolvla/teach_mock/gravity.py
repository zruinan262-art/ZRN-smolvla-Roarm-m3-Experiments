"""002 · 仅检验重力作用方向的几何敏感性。URDF 参数未经过 S 实机辨识，不能用于支撑选型。"""
from m2 import *
from camera_mock import fk, TREE, NODES, values
from drag_demo import sealed
from scene import URDF
import numpy as np

def main():
    profile=read(OUT/"drag.json")
    _,rows,_=sealed(profile)
    # 每个转动关节以上游到下游的顺序连接一个 link。力矩除以下游连杆总重，得到等效力臂。
    links=NODES[1:]
    inertials=[TREE.find("link[@name='"+k+"']/inertial") for k in links]
    mass=np.array([float(x.find("mass").attrib["value"]) for x in inertials])
    centers=np.array([[*values(x.find("origin"),"xyz"),1.] for x in inertials])
    weight=mass[::-1].cumsum()[::-1]
    check(np.all(weight>0),"NO_INERTIAL_DATA")
    def locations(q):
        matrices=fk(q)
        transforms=np.array([matrices[k] for k in links])
        return transforms,np.einsum("nij,nj->ni",transforms,centers)[:,:3]
    def moment(q):
        trans,com=locations(q)
        return np.array([sum(mass[i:]*np.cross(trans[i,:3,2],com[i:]-trans[i,:3,3])[:,2]) for i in range(6)])
    def height(q):
        return sum(mass*locations(q)[1][:,2])
    result=[]
    delta=1e-6
    residual=0.
    for j,r in enumerate(rows):
        q=np.array(r["state_rad"])
        analytic=moment(q)
        if j%25==0:
            fd=np.array([(height(q+d)-height(q-d))/(2*delta) for d in np.eye(6)*delta])
            residual=max(residual,float(max(abs(fd-analytic))))
        result.append(1000*np.abs(analytic)/weight)
    check(residual<1e-8,"GRAVITY_DIFFERENCE")
    a=np.array(result)
    check(a[:,0].max()<.001 and a[:,1:4].max()>1,"AXES_OR_ORIENTATION")
    # 这里只能证明在该模型、该姿态下有重力项，严禁把质量和力臂外推到实际负载及制动力矩。
    out=dict(**FLAGS,id=ID+"/DRAG-H",episode=profile["episode"],sample_count=len(rows),
             file_hash=sha(URDF),calibrated_mass=False,hardware_load_rating=None,brake_verified=False,
             use="GEOMETRY_DIAGNOSTIC_ONLY",no_load_no_hands=True,method="abs(d sum(m*z)/dq)/sum(descendant m)",
             lever_arm_mm_by_joint={j:dict(min=round(float(x.min()),4),max=round(float(x.max()),4)) for j,x in zip(JOINTS,a.T)},
             finite_difference_residual_kg_m=residual,not_modelled=["cables","external_load","friction","brake","support","person"])
    fresh(OUT/"gravity.json",out)
    print(out["lever_arm_mm_by_joint"],"model only",residual)

if __name__=="__main__":
    main()
