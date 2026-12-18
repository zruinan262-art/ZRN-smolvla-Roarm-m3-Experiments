"""用已关闭的 M1 档案验证 M2 观测输入。只写隔离的观测集，不推断动作。"""
from pathlib import Path
import sys,json,os,hashlib
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"resume_001"))
from active_vision import active_profile,image_input
from common import STATE,FRONT,NAMES,read,sha
from protocol import physical
from lerobot.datasets.lerobot_dataset import LeRobotDataset,CODEBASE_VERSION
from lerobot.datasets.feature_utils import validate_frame
assert __debug__ and os.name!="nt" and CODEBASE_VERSION=="v3.0"
ROOT=Path("/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/mvp-final-001-20261218T033807Z")
src=ROOT/"analysis-001"
out=ROOT/"M2-PREP-001"
stats=read(src/"stats.json")
proof=read(src/"independent.json")
assert proof["closed"]==1 and proof["valid"]==26 and proof["no_reuse"] and not stats["reason"]
assert stats["pairs"]["100"]==25 and stats["rx_hz"]>=5 and stats["kind"]=="REAL_STATIC_OBSERVATION"
profile=active_profile()[1]
features={FRONT:dict(dtype="image",shape=(256,256,3),names=["height","width","channels"]),
          STATE:dict(dtype="float32",shape=(6,),names=NAMES)}
def observation(row):
    assert row["status"]=="HOST_PAIR" and row["action"] is None and not row["training_eligible"]
    path=src/row["image"]
    assert sha(path)==row["image_sha256"]
    q=physical(row["state"]["wire_rad"],"wire_rad")
    assert np.array_equal(q,np.asarray(row["state"]["q"],np.float32))
    return {STATE:q,FRONT:image_input(path.read_bytes()),"task":"Static observation only"}
rows=[json.loads(line) for line in (src/"sync.jsonl").read_bytes().splitlines()]
assert len(rows)==25
try:validate_frame(observation(rows[0]),dict(features,action=features[STATE]))
except ValueError as exc:assert "action" in str(exc)
else:raise RuntimeError("ACTION_REQUIRED")
out.mkdir(exist_ok=True)
dsroot=out/"observations"
repo="local/m3s_m1_static_observations"
if not dsroot.exists():
    ds=LeRobotDataset.create(repo,5,root=dsroot,robot_type="roarm_m3_s",features=features,use_videos=False)
    try:
        for row in rows:ds.add_frame(observation(row))
        ds.save_episode(parallel_encoding=False)
    finally:ds.finalize()
ds=LeRobotDataset(repo,root=dsroot)
assert len(ds)==25 and "action" not in ds.features
times=[]
for i,r in enumerate(rows):
    actual=ds[i]
    ref=observation(r)
    assert np.array_equal(actual[STATE].numpy(),ref[STATE])
    assert np.array_equal(np.rint(actual[FRONT].numpy().transpose(1,2,0)*255).astype(np.uint8),ref[FRONT])
    times.append(dict(index=i,slot=r["slot"],tx_ns=r["tx_ns"],rx_ns=r["rx_ns"],camera_ns=r["camera"]["camera_ns"],gap_ms=r["host_gap_ms"]))
doc=dict(id="M2-PREP-001",source=stats["id"],kind=stats["kind"],profile=profile,frames=len(ds),
         sync_sha256=sha(src/"sync.jsonl"),clock="WINDOWS_MONOTONIC_NS",timestamps=times,
         nominal_fps=5,axis_names=NAMES,unit="rad",action_label="UNAVAILABLE",training_eligible=False,
         hardware_enabled=False,action_adapter="LOCKED",readback="PASS",format=CODEBASE_VERSION)
(out/"verified.json").write_text(json.dumps(doc,indent=2))
print("OBSERVATIONS_VERIFIED",len(ds))
