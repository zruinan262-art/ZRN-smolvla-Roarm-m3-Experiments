"""只启动已有 MoveIt 离线 C++ 检查进程。stdin 是位姿数组，stdout 只有几何诊断。"""
from __future__ import annotations

from m2 import C, M, ROOT, RAW, OUT, check, read, sha, fresh
from pathlib import Path
import math
import os
import select
import subprocess
import time
import xml.etree.ElementTree as ET

URDF=M/"roarm_m3.urdf"
SRDF=ROOT.parent/"src/roarm_main/roarm_moveit/config/roarm_m3/roarm_m3.srdf"
WORKSPACE=ROOT/"m3s/offline/workspace.json"
SRC=ROOT/"m3s/offline/scene_check.cpp"
TOOL=Path("/tmp/m3s-offline-scene-build/scene_check")
if not TOOL.is_file() or TOOL.stat().st_mtime<SRC.stat().st_mtime:
    TOOL=C/"moveit-build/scene_check"

SPACING=.002
MAX_SPEED=read(WORKSPACE)["candidate_envelope"]["offline_screen_speed_rad_s"]


def limits():
    joints=ET.parse(URDF).findall("joint[@type='revolute']")
    check([j.attrib["name"] for j in joints]==["base_link_to_link1","link1_to_link2","link2_to_link3",
          "link3_to_link4","link4_to_link5","link5_to_gripper_link"],"URDF_ORDER")
    return [(float(j.find("limit").attrib["lower"]),float(j.find("limit").attrib["upper"])) for j in joints]


def report():
    return {"model":"roarm_m3 provisional", "calibrated_for_S":False, "limits":limits(),
            "sample_spacing_rad":SPACING,"speed_screen_rad_s":MAX_SPEED,
            "sha256":{str(p):sha(p) for p in (URDF,SRDF,WORKSPACE,SRC,TOOL,ROOT/"smolvla/collision_audit/audit.cpp")}}


class Geometry:
    """数据尾加一行哨兵作消息边界。保留既有场景的额外 strict_self 检查，不修改 ACM。"""
    def __init__(self):
        self.buffer=b""
        self.row=0
        self.count=0
        self.process=subprocess.Popen([str(TOOL),str(URDF),str(SRDF),str(WORKSPACE),"--audit-stdin"],
              stdin=subprocess.PIPE,stdout=subprocess.PIPE,bufsize=0)
        self.bounds=limits()

    def __enter__(self):
        return self

    def __exit__(self,*exc):
        self.close()

    def close(self):
        p=self.process
        if p.stdin and not p.stdin.closed:
            p.stdin.close()
        try:
            p.wait(timeout=2)
        except subprocess.TimeoutExpired:
            p.kill()
            p.wait(timeout=2)
        p.stdout.close()

    def poses(self, points):
        check(self.process.poll() is None,"MOVEIT_OFFLINE_UNAVAILABLE")
        check(0<len(points)<=128 and all(len(q)==6 and all(map(math.isfinite,q)) for q in points),"BAD_POSE")
        text="".join(" ".join("%.13g"%float(v) for v in q)+"\n" for q in [*points,points[-1]])
        end=self.row+len(points)
        marker=("sample\t%d\t"%end).encode()
        timeout=time.monotonic()+1.
        packet=text.encode()
        while packet:
            n=os.write(self.process.stdin.fileno(),packet)
            check(n>0,"MOVEIT_PIPE")
            packet=packet[n:]
        while marker not in self.buffer:
            delay=timeout-time.monotonic()
            check(delay>0 and select.select([self.process.stdout],[],[],delay)[0],"MOVEIT_TIMEOUT")
            piece=os.read(self.process.stdout.fileno(),65536)
            check(bool(piece) and len(self.buffer)<262144,"MOVEIT_PIPE")
            self.buffer+=piece
        pos=self.buffer.index(marker)
        rows=self.buffer[:pos].decode().splitlines()
        self.buffer=self.buffer[pos:]
        out=[]
        current=None
        for line in rows:
            cells=line.split("\t")
            if cells[0]=="sample":
                if int(cells[1])<self.row:
                    current=None
                    continue
                check(int(cells[1])==self.row+len(out),"MOVEIT_ORDER")
                current={"limits":cells[2]=="1","contacts":[]}
                out.append(current)
            elif current is not None:
                if cells[0]=="workspace":
                    current.update(tcp_m=list(map(float,cells[1:4])),max_z=float(cells[4]),
                                   workspace=cells[5:7]==["1","1"])
                elif cells[0]=="contact":
                    current["contacts"].append(cells[1:])
                else:
                    raise ValueError("MOVEIT_FORMAT")
        check(len(out)==len(points) and all("workspace" in d for d in out),"MOVEIT_PARTIAL")
        self.row=end+1
        self.count+=len(out)
        return out

    def path(self,prev,q,elapsed,measured):
        check(len(prev)==len(q)==len(measured)==6 and
              all(type(v) in (float,int) and math.isfinite(v) for pose in (prev,q,measured) for v in pose),
              "NONFINITE_TARGET")
        check(all(lo<=v<=hi for pose in (prev,q,measured) for v,(lo,hi) in zip(pose,self.bounds)),
              "JOINT_LIMIT")
        peak=max(abs(a-b) for a,b in zip(prev,q))
        check(0<elapsed<=.1 and peak<=elapsed*MAX_SPEED+1e-10,"SPEED_LIMIT")
        # 除相邻指令插值，同时筛查跟随滞后时的反馈到候选终点。不得仅检查终点。
        points=[]
        for src in [prev,measured]:
            peak2=max(abs(a-b) for a,b in zip(src,q))
            check(peak2<=.06,"TRACKING_ERROR")
            n=max(1,math.ceil(peak2/SPACING))
            points.extend([[a+(b-a)*i/n for a,b in zip(src,q)] for i in range(n)])
        points.append(q)
        result=self.poses(points)
        for r in result:
            check(r["limits"],"JOINT_LIMIT")
            check(not r["contacts"],"MOVEIT_COLLISION")
            check(r["workspace"],"WORKSPACE")
        return dict(moveit="SAMPLED_CLEAR_DIAGNOSTIC",samples=len(result),tcp_m=result[-1]["tcp_m"],
                    max_speed_rad_s=peak/elapsed,real_motion_approved=False)
