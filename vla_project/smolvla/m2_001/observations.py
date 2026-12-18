"""沿用 M2-PREP-001 的原生 LeRobot v3 观测写入，不生成 action，不将静态检查冒充拖动。"""
from pathlib import Path
import os,sys,json
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"static_m1/resume_001"))
from active_vision import active_profile,image_input
from common import STATE,FRONT,NAMES,read,sha,BASE
from protocol import physical
from lerobot.datasets.lerobot_dataset import LeRobotDataset,CODEBASE_VERSION
from lerobot.datasets.feature_utils import validate_frame
assert __debug__ and os.name!="nt" and CODEBASE_VERSION=="v3.0"
root=BASE/"M3S-SMOL-TRAIN-002/runs/M2-001"
src=Path(sys.argv[1]).resolve()
m2=root.parent/"M2-002"
multi_root=m2.parent/"M2-011"
multi_real=src.parent==multi_root/"HUMAN_ASSISTED"
multi=multi_real or src.is_relative_to(multi_root/"checks")
if multi:assert src.name.startswith("EP-") and src.name[3:].isdigit()
assisted_real=src.parent==m2.parent/"M2-010.1/HUMAN_ASSISTED" and (src.name=="M2-010.1" or (src.name.startswith("M2-010.1-R") and src.name[10:].isdigit()))
assisted=multi or assisted_real or (src.is_relative_to(m2.parent/"M2-010.1/checks") and src.name=="M2-010.1")
ball=assisted or src==m2/"M2-010" or (src.is_relative_to(m2.parent/"M2-010/checks") and src.name=="M2-010")
episode=ball or src in (m2/"M2-006",m2/"M2-006-R1",m2/"M2-006-R2") or (src.is_relative_to(m2/"checks") and src.name=="M2-006")
assert episode or src.is_relative_to(root/"checks") or src.parent==root/"episodes"
s=read(src/"summary.json")
if assisted:assert s["task"]["mode"]=="HUMAN_ASSISTED" and not s["task"]["training_eligible"]
if multi:
    task=s["task"]
    if task.get("plan")=="M2-011.1":
        result=read(src/"outcome.json")
        assert result["outcome"]=="成功" and result["summary_sha256"]==sha(src/"summary.json")
        assert result["layout"]==task["layout"] and result["code"]==task["code"]
        assert task["split"]==result["split"]==dict(A="train",B="train",C="train",D="validation",E="test")[task["layout"]]
    choices=[f"Put the {c} ball into the {b} basket." for c in ("red","green","blue") for b in ("left","right")]
    assert task["take"]==src.name and task["code"] in {f"{j:02d}" for j in range(1,7)}
    assert task["language"]==choices[int(task["code"])-1]
if episode:
    assert s["id"]==("M2-011" if multi else "M2-010.1" if assisted else "M2-010" if ball else "M2-006") and s["kind"]==("REAL_MANUAL_DRAG_OBSERVATION" if src.parent==m2 or assisted_real or multi_real else "SYNTHETIC_TEST")
    assert s["paired"]>0 and s["action_label"] is None
    if s["reason"]:
        # 只读诊断此次停在发送前的调度中止。绝不将其升级为完整示教。
        assert src==m2/"M2-006-R1" and s["reason"]=="DEADLINE" and s["changes"]==0
        assert sha(src/"session.json")=="9ebc5969a816423fad30ed547cdf52457d98b2570a637566808d619ae9423646"
        log=read(src/"session.json")
        assert log["closed"] and not log["serial_errors"] and not log["reader_reason"]
        assert all(r["valid"] for r in log["requests"]) and sha(src/"rx.bin")==log["raw_sha256"]
else:
    assert s["kind"]==("REAL_DRAG_OBSERVATION" if src.parent==root/"episodes" else "M1_ARCHIVE_CHECK")
    assert read(src/"decision.json")["action"]=="save" and s["complete"] and not s["reason"] and s["paired"]==25
assert s["training_eligible"] is False
for line in (src/"SHA256SUMS").read_text().splitlines():
    digest,name=line.split("  ")
    assert (src/name).resolve().is_relative_to(src) and sha(src/name)==digest
out=src/"lerobot-observation-only"
if multi and task.get("plan")=="M2-011.1":
    sys.path.insert(0,str(HERE.parent/"m2_002"))
    from layout_roi import observation_profile
    profile,image_input=observation_profile()
    assert task["roi_xywh"]==profile["xywh"] and task["roi_version"]==profile["version"]
else:profile=active_profile()[1]
features={FRONT:dict(dtype="image",shape=(256,256,3),names=["height","width","channels"]),
          STATE:dict(dtype="float32",shape=(6,),names=NAMES)}
def observation(row):
    assert row["status"]=="HOST_PAIR" and row["action"] is None and not row["training_eligible"]
    path=src/row["image"]
    assert sha(path)==row["image_sha256"]
    q=physical(row["state"]["wire_rad"],"wire_rad")
    assert np.array_equal(q,np.asarray(row["state"]["q"],np.float32))
    return {STATE:q,FRONT:image_input(path.read_bytes()),"task":s["task"]["language"] if ball else "Observation only"}
rows=[json.loads(line) for line in (src/"sync.jsonl").read_bytes().splitlines()]
assert all(r["slot"]==i and r["action"] is None for i,r in enumerate(rows))
if episode:
    assert len(rows)==s["planned"]
    rows=[r for r in rows if r["paired_index"] is not None]
    assert all(r["state"]["torque"]==[0]*6 for r in rows)
assert len(rows)==s["paired"]
try:validate_frame(observation(rows[0]),dict(features,action=features[STATE]))
except ValueError as exc:assert "action" in str(exc)
else:raise RuntimeError("ACTION_REQUIRED")
out.mkdir(exist_ok=True)
dsroot=out/"observations"
repo="local/m3s_m2_observations"
if not dsroot.exists():
    ds=LeRobotDataset.create(repo,5,root=dsroot,robot_type="roarm_m3_s",features=features,use_videos=False)
    try:
        for i,row in enumerate(rows):
            if i and row["slot"]!=rows[i-1]["slot"]+1:
                ds.save_episode(parallel_encoding=False)
            ds.add_frame(observation(row))
        ds.save_episode(parallel_encoding=False)
    finally:ds.finalize()
ds=LeRobotDataset(repo,root=dsroot)
assert len(ds)==len(rows) and "action" not in ds.features
times=[]
for i,r in enumerate(rows):
    actual=ds[i]
    ref=observation(r)
    if ball:assert actual["task"]==s["task"]["language"]==(task["language"] if multi else "Put the red ball into the left basket.")
    assert np.array_equal(actual[STATE].numpy(),ref[STATE])
    assert np.array_equal(np.rint(actual[FRONT].numpy().transpose(1,2,0)*255).astype(np.uint8),ref[FRONT])
    times.append(dict(index=i,slot=r["slot"],tx_ns=r["tx_ns"],rx_ns=r["rx_ns"],camera_ns=r["camera"]["camera_ns"],gap_ms=r["host_gap_ms"]))
assert all(r["roi_xywh"]==profile["xywh"] and 0<=r["host_gap_ms"]<=100 for i,r in enumerate(rows))
with (out/"verified.json").open("x") as f:
    json.dump(dict(kind=s["kind"],layout=task.get("layout") if multi else None,split=task.get("split") if multi else None,mode="HUMAN_ASSISTED" if assisted else None,source_stop=s.get("reason"),observed_changes=s.get("changes"),readback=len(ds),fps=5,profile=profile,training_eligible=False,
        action_label=None,axis_names=NAMES,timestamps=times),f,indent=2)
print("M2_OBSERVATIONS_READ_BACK",len(ds))
