"""由本地 URDF 正向运动学与 7 件 STL 合成虚拟前视图。不打开摄像头。"""
from __future__ import annotations

from m2 import *
from scene import URDF, WORKSPACE
from mock_axes import START, rad
from functools import lru_cache
from math import sin,cos,pi
import ctypes as ct
from urllib.parse import urlparse
from xml.etree import ElementTree as xml
import numpy as np
import cv2

cv2.setNumThreads(1)
# 仅为测试布景。球中心、左筐中心由虚拟夹爪位置定义，不代表已测的物理工具中心。
PICK=(-161,370,1291,96,0,468)
DROP=(160,274,1219,60,0,306)
RADIUS=.022
CAMERA=np.array([.184,.005,.143,-.35,-1.,.93,.572],np.float64)
TREE=xml.parse(URDF)
SUPPORT=-read(WORKSPACE)["base_support"]["mesh_support_plane_z_in_base_m"]
NODES=("base_link","link1","link2","link3","link4","link5","gripper_link")


def values(el,name):
    return list(map(float,el.get(name,"0 0 0").split()))


def transform(origin):
    a,b,c=values(origin,"rpy")
    ca,cb,cc=cos(a),cos(b),cos(c)
    sa,sb,sc=sin(a),sin(b),sin(c)
    t=np.eye(4)
    t[:3,3]=values(origin,"xyz")
    t[:3,:3]=[[cc*cb,cc*sb*sa-sc*ca,cc*sb*ca+sc*sa],
                [sc*cb,sc*sb*sa+cc*ca,sc*sb*ca-cc*sa],[-sb,cb*sa,cb*ca]]
    return t


@lru_cache(None)
def chain():
    edges=[]
    for j in TREE.findall("joint"):
        name=j.find("child").attrib["link"]
        mat=transform(j.find("origin"))
        if name=="base_link":
            mat[2,3]=SUPPORT
        move=j.attrib["type"]=="revolute"
        if move:
            check(values(j.find("axis"),"xyz")==[0,0,1],"MODEL_AXIS")
        edges.append((j.find("parent").attrib["link"],name,mat,move))
    return edges


def fk(q):
    mats={"world":np.eye(4)}
    joints=iter(q)
    for parent,child,mat,move in chain():
        link=mats[parent]@mat
        if move:
            a=next(joints)
            x,y=cos(a),sin(a)
            rot=np.eye(4)
            rot[:2,:2]=[[x,-y],[y,x]]
            link=link@rot
        mats[child]=link
    return mats


def tcp(q):
    return fk(q)["hand_tcp"][:3,3]


def reference_ball():
    p=tcp(rad(PICK)).copy()
    p[2]=RADIUS
    return p


def basket():
    p=tcp(rad(DROP)).copy()
    p[2]=.006
    return p


def box(center,dimensions):
    # 三角形采用朝外法向量。
    pts=np.array([[i,j,k] for k in (-1,1) for j in (-1,1) for i in (-1,1)])*dimensions/2+center
    tri=[]
    for i,j,k,l in [(0,2,3,1),(4,5,7,6),(0,1,5,4),(2,6,7,3),(0,4,6,2),(1,3,7,5)]:
        tri+= [[i,j,k],[i,k,l]]
    return pts[tri]


def sphere():
    n=32;m=22
    ring=np.array([[RADIUS*np.array([cos(a)*sin(t),sin(a)*sin(t),cos(t)])
                    for a in np.linspace(0,2*pi,n+1)] for t in np.linspace(0,pi,m+1)])
    p=[]
    for j in range(m):
        for i in range(n):
            p.extend([[ring[j,i],ring[j+1,i],ring[j+1,i+1]],[ring[j,i],ring[j+1,i+1],ring[j,i+1]]])
    return np.asarray(p)


def load_triangles(name):
    el=TREE.find(f"link[@name='{name}']/visual")
    mesh=el.find("geometry/mesh")
    path=Path(urlparse(mesh.attrib["filename"]).path)
    check(path.is_file() and path.suffix==".stl" and path.resolve().is_relative_to(ROOT.parent),"UNKNOWN_GEOMETRY")
    data=path.read_bytes()
    n=int.from_bytes(data[80:84],"little")
    check(len(data)==84+50*n,"STL")
    tri=np.frombuffer(data,dtype=[('normal','<f4',3),('p','<f4',(3,3)),('attr','<u2')],offset=84)["p"]
    t=transform(el.find("origin"))
    return (tri*values(mesh,"scale"))@t[:3,:3].T+t[:3,3]


class SimulatorCamera:
    def __init__(self,n=640):
        check(200<=n<=1280,"RENDER_SIZE")
        self.n=n
        self.lib=ct.CDLL(str(C/"raster.so"))
        self.draw=self.lib.draw
        self.draw.restype=None
        self.draw.argtypes=[ct.c_int]+[ct.c_void_p]*5+[ct.c_int,ct.c_void_p,ct.c_void_p,ct.c_uint32]
        meshes=[load_triangles(x) for x in NODES]
        # 配色与箱体是合成场景专用。实际设备与箱体几何尚未标定。
        palette=[[72,57,44,24],[95,78,54,36],[148,119,83,33],[108,92,66,32],
                 [85,69,46,40],[89,75,55,40],[124,106,74,47]]
        meshes.append(sphere())
        palette.append([30,46,226,102])
        left=basket()
        def cube(x,y,z,a,b,c):
            return box(left+[x,y,z],np.array([a,b,c]))
        rim=[]
        for side in (-1,1):
            rim.extend([cube(.062*side,0,.018,.005,.121,.038),cube(0,.055*side,.018,.124,.005,.038)])
        meshes.append(np.vstack(rim))
        palette.append([248,245,240,14])
        meshes.append(cube(0,0,-.002,.122,.111,.004))
        palette.append([200,194,166,3])
        # 远侧带蓝色边缘，便于观察入筐与遮挡。
        meshes.append(cube(0,.055,.039,.127,.007,.005))
        palette.append([160,133,29,18])
        self.colors=np.ascontiguousarray(palette,np.float64)
        self.models=np.array([np.eye(4)]*len(meshes),dtype=np.float64)
        self.mesh=np.ascontiguousarray(np.vstack([np.column_stack([m.reshape(-1,9),np.full(len(m),i)])
                                    for i,m in enumerate(meshes)]),np.float32)
        self.table=self.floor()
        self.base=np.full((1080,1920,3),[220,226,224],np.uint8)

    def floor(self):
        n=self.n
        eye=CAMERA[3:6]/np.linalg.norm(CAMERA[3:6])
        right=np.cross([0.,0.,1.],eye)
        right/=np.linalg.norm(right)
        up=np.cross(eye,right)
        y,x=np.mgrid[0:n,0:n]/n-.5
        o=CAMERA[:3]+(x[:,:,None]*right-y[:,:,None]*up)*CAMERA[6]
        surface=o-o[:,:,2:3]/eye[2]*eye
        a,b=surface[:,:,0],surface[:,:,1]
        ramp=1-.19*(x*x+y*y)+.035*y
        table=ramp[:,:,None]*np.array([229,234,231])
        grid=(np.abs(a/.05-np.rint(a/.05))<.006)|(np.abs(b/.05-np.rint(b/.05))<.006)
        table[grid]-=7
        table[(a<-.045)|(a>.52)|(b>.38)|(b<-.42)]*=[.75,.76,.73]
        ref=reference_ball()
        ring=np.hypot(a-ref[0],b-ref[1])
        table[(ring>.033)&(ring<.0345)]=[170,175,159]
        return np.uint8(table)

    def frame(self,q,ball,sequence):
        n=self.n
        mats=fk(q)
        self.models[:7]=[mats[k] for k in NODES]
        self.models[7,:3,3]=ball
        a=self.table.copy()
        mask=np.empty((n,n),np.uint8)
        shadow=np.zeros_like(mask)
        addr=lambda ar:ar.ctypes.data
        self.draw(n,addr(a),addr(mask),addr(shadow),addr(CAMERA),addr(self.mesh),len(self.mesh),
                  addr(self.models),addr(self.colors),int(sequence)+1027)
        small=cv2.resize(shadow,(n//4,n//4),interpolation=cv2.INTER_AREA)
        blur=cv2.resize(cv2.GaussianBlur(small,(0,0),1.75),(n,n))
        dark=cv2.bitwise_and(cv2.convertScaleAbs(blur,alpha=.18),mask)
        return cv2.subtract(a,cv2.cvtColor(dark,cv2.COLOR_GRAY2BGR))

    def jpeg(self,q,ball,sequence,preview=False):
        frame=self.frame(q,ball,sequence)
        if not preview:
            full=self.base.copy()
            full[4:1059,800:1888]=cv2.resize(frame,(1088,1055),interpolation=cv2.INTER_LINEAR)
            frame=full
        ok,data=cv2.imencode(".jpg",frame,[cv2.IMWRITE_JPEG_QUALITY,91 if not preview else 86])
        check(ok,"MOCK_CAMERA")
        return data.tobytes()


if __name__=="__main__":
    cam=SimulatorCamera(640)
    imgs=[]
    for i,values0 in enumerate([START,PICK,[*PICK[:5],306],DROP]):
        q=rad(values0)
        print("tcp",np.round(tcp(q),4),flush=True)
        p=reference_ball() if i<3 else tcp(q)
        imgs.append(cv2.resize(cam.frame(q,p,i),(446,446)))
    t=time.perf_counter()
    for i in range(25):
        _=cam.jpeg(q,p,i,True)
    print("render ms",40*(time.perf_counter()-t))
    cv2.imwrite(str(C/"camera-design.jpg"),np.vstack([np.hstack(imgs[:2]),np.hstack(imgs[2:])]))
