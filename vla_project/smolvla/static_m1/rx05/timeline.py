"""RX05 主机时序，实机与纯合成流严格分离。无设备 API 或控制命令。"""
from pathlib import Path
from bisect import bisect_right
from collections import Counter
import hashlib
import json
import math
import os
import sys
import numpy as np

HERE = Path(__file__).resolve().parent
M1 = HERE.parent
VLA = M1.parents[1]
PREV = M1/"resume_001"
sys.path[:0] = [str(HERE),str(M1),str(PREV),str(VLA),str(VLA/"m3s/camera/fast_track_002")]
from resume_001.observations import panel_row
from inventory import ACTIVE_XYWH, ROI_SHA, read_preview_roi

ID = "M3S-SMOL-TRAIN-002.7-M1-RX05"
F = Path("F:/VLA_Resources" if os.name=="nt" else "/mnt/f/VLA_Resources")
BASE = F/"SmolVLA/M3S-SMOL-TRAIN-002"
SITE = BASE/"static/rx05-20261217T143328Z"
RX04 = BASE/"static/rx-20261217T142711Z"
ROI = F/"Camera/CAM-001/Outputs/CAM-FAST-TRACK-003/roi.json"
CHECK = SITE/"checks"
HZ, COUNT, PERIOD = 10,100,100_000_000
REAL, SYN = "REAL_STATIC_OBSERVATION","SYNTHETIC_TEST"
CLOCK = "WINDOWS_MONOTONIC_NS"
GUARD = dict(training_eligible=False, action_targets=0, application_tx_bytes=0,
             arm_commands=0, action_adapter="LOCKED", physical_sync_ms=None, verified_pairs=0)


def need(v,code):
    if not v:
        raise ValueError(code)


def read(path):
    return json.loads(path.read_bytes())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def create(path,data):
    with path.open("xb") as f:
        f.write(data)


def put(path,data):
    create(path,(json.dumps(data,ensure_ascii=False,allow_nan=False,indent=2)+"\n").encode())


def check_config():
    cfg=read(M1/"phase1.json")
    expected=dict(target_hz=10,period_ms=100,max_clock_uncertainty_ms=5,grid_tolerance_ms=15,
                  max_state_age_ms=80,max_pair_skew_ms=50,fill_missing_samples=False,
                  per_axis_read_success_and_freshness_required=True,action_adapter="LOCKED",
                  hardware_next_phase=False,training_eligible=False)
    need(all(cfg[k]==v for k,v in expected.items()),"PHASE1_DRIFT")
    need(sha(ROI)==ROI_SHA and read_preview_roi(ROI.read_bytes())==list(ACTIVE_XYWH)==[560,4,1328,1055],
         "FORMAL_ROI_DRIFT")
    return expected


class Model:
    """离线导出的既有 URDF 齐次变换。只用于显示，位置未经实机标定。"""
    def __init__(self,model):
        self.NODES=tuple(model["nodes"])
        self.edges=[(parent,child,np.asarray(a,dtype=float),move)
                    for parent,child,a,move in model["chain"]]
        need(len(self.NODES)==7 and sum(e[-1] for e in self.edges)==6,"MODEL")

    def fk(self,q):
        result={"world":np.eye(4)}
        angles=iter(q)
        for parent,child,mat,move in self.edges:
            t=result[parent]@mat
            if move:
                a=next(angles)
                rot=np.eye(4)
                rot[:2,:2]=[[math.cos(a),-math.sin(a)],[math.sin(a),math.cos(a)]]
                t=t@rot
            result[child]=t
        return result


def hz(times):
    if len(times)<2 or times[-1]<=times[0]:
        return None
    return round((len(times)-1)*1e9/(times[-1]-times[0]),5)


def safe_state(row):
    need(row.get("action") is None and row.get("training_eligible") is False and
         row.get("fresh") is None and len(row["q"])==len(row["wire_rad"])==6 and
         all(type(x) in (float,int) and math.isfinite(x) for x in row["q"]+row["wire_rad"]) and
         row["q"][:5]==row["wire_rad"][:5] and
         abs(row["q"][5]-(math.pi-row["wire_rad"][5]))<1e-8,"UNTRUSTED_STATE")


def timestamped_grid(kind,clock,start,stop,frames,states,*,ended,reason=None):
    """每槽选择离槽中心最近的相机读回。关节只匹配在相机前到达且未使用的整包。
    物理同步验证需要曝光及逐轴成功、序号和采样时刻，故仅报告主机到达差。
    """
    need((kind,clock) in ((REAL,CLOCK),(SYN,"MOCK_NS")),"SOURCE")
    need(type(start) is int and start>0 and start<=stop<=start+COUNT*PERIOD,"WINDOW")
    need(not ended or (stop==start+COUNT*PERIOD and reason is None),"EARLY_EXIT")
    chosen={}
    last=last_seq=-1
    for i,c in enumerate(frames):
        t=c["mono_ns"]
        need(c["kind"]==kind and c["clock"]==clock and c["seq"]>last_seq and
             type(t) is int and last<t and start<=t<stop and c["before_ns"]<=t and
             type(c["utc_ns"]) is int and c["utc_ns"]>0,"FRAME")
        last,last_seq=t,c["seq"]
        k=(t-start)//PERIOD
        score=abs(t-(start+k*PERIOD+PERIOD//2))
        if k not in chosen or score<chosen[k][0]:
            chosen[k]=score,i
    ts=[]
    for i,s in enumerate(states):
        safe_state(s)
        need(s["kind"]==kind and s["clock"]==clock and type(s["rx_ns"]) is int and
             s["rx_index"]==i and (not ts or s["rx_ns"]>=ts[-1]) and
             type(s["utc_ns"]) is int and s["utc_ns"]>0,"STATE")
        ts.append(s["rx_ns"])
    repeats=Counter(ts)
    used=-1
    slots=[]
    for i in range(COUNT):
        center=start+i*PERIOD+PERIOD//2
        item=dict(slot=i,center_ns=center,camera_seq=None,camera_ns=None,camera_utc_ns=None,
                  grid_ms=None,grid_ok=None,rx_index=None,rx_ns=None,rx_utc_ns=None,arrival_ms=None,
                  state_grid_age_ms=None,sync_ms=None,verified=False,action=None)
        if i not in chosen:
            item["status"]="MISSING_CAMERA" if center<stop else "STOPPED"
        else:
            c=frames[chosen[i][1]]
            t=c["mono_ns"]
            item.update(camera_seq=c["seq"],camera_ns=t,camera_utc_ns=c["utc_ns"],
                        grid_ms=(t-center)/1e6,grid_ok=abs(t-center)<=15_000_000)
            j=bisect_right(ts,t)-1
            if j<0 or ts[j]<start:
                item["status"]="NO_FEEDBACK"
            elif repeats[ts[j]]>1 or states[j]["coalesced"]:
                item["status"]="COALESCED"
            elif j<=used:
                item["status"]="ALREADY_USED"
            elif t-ts[j]>50_000_000:
                item["status"]="OUTSIDE_50MS"
            elif center-ts[j]>80_000_000:
                item["status"]="STALE"
            else:
                used=j
                item.update(status="ARRIVAL_ONLY",rx_index=j,rx_ns=ts[j],
                            rx_utc_ns=states[j]["utc_ns"],arrival_ms=(t-ts[j])/1e6,
                            state_grid_age_ms=(center-ts[j])/1e6)
        slots.append(item)
    arrivals=[x["arrival_ms"] for x in slots if x["arrival_ms"] is not None]
    actual=[x["camera_ns"] for x in slots if x["camera_ns"] is not None]
    in_window=[v for v in ts if start<=v<stop]
    return dict(id=ID,kind=kind,clock=clock,start_ns=start,stop_ns=stop,full_window=ended,reason=reason,
                roi_xywh=list(ACTIVE_XYWH),roi_sha256=ROI_SHA,goal_hz=HZ,slot_count=COUNT,
                duration_ms=(stop-start)/1e6,source_frames=len(frames),saved_frames=len(actual),
                camera_hz=hz([v["mono_ns"] for v in frames]),sample_hz=hz(actual),
                grid_outliers=sum(x["grid_ok"] is False for x in slots),received_states=len(in_window),
                packet_hz=hz(in_window),arrival_pairs=len(arrivals),axis_freshness=None,
                gap_median_ms=None if not arrivals else float(np.median(arrivals)),
                gap_p95_ms=None if not arrivals else float(np.percentile(arrivals,95)),
                outcome_counts=dict(Counter(s["status"] for s in slots)),slots=slots,**GUARD)


class Frames:
    """采集时只保留当前槽最优图像。提交回调仅在已有真实帧时运行。"""
    def __init__(self,kind,clock,start,save):
        self.kind,self.clock,self.start,self.save=kind,clock,start,save
        self.all=[]
        self.saved={}
        self.pending=None

    def add(self,image,stamp):
        seq,before,ts,utc=stamp
        if not self.start<=ts<self.start+COUNT*PERIOD:
            return
        need(not self.all or self.all[-1]["mono_ns"]<ts,"CLOCK_ORDER")
        k=(ts-self.start)//PERIOD
        score=abs(ts-(self.start+k*PERIOD+PERIOD//2))
        row=dict(kind=self.kind,clock=self.clock,seq=seq,mono_ns=ts,before_ns=before,utc_ns=utc)
        if self.pending and self.pending[0]!=k:
            self.commit()
        self.all.append(row)
        if self.pending is None or score<self.pending[1]:
            self.pending=(k,score,row,image)

    def commit(self):
        if self.pending:
            k,_,row,image=self.pending
            self.pending=None
            need(k not in self.saved,"DOUBLE_SLOT")
            self.save(k,row,image)
            self.saved[k]=row["seq"]


def show_point(s,model,hz_value,ms):
    safe_state(s)
    # JavaScript 各字段独立显示。纳秒用字符串传输，避免超出 JS 整数精度。
    view=panel_row(s,model,hz_value,ms)
    for key in ("rx_ns","utc_ns"):
        view[key]=str(view[key])
    return view
