"""离线独立核对每个报文、CSV、所有图像与时间配对。保留时序异常的原始分类。"""
from session_mvp import *
Model=e.Model
PERIOD=joint.PERIOD
from collections import Counter
import cv2,numpy as np
import csv,json,hashlib,math
from pathlib import Path
from math import sin,cos
from evidence import distribution
OUT=SITE/"analysis-001"
FW=Path("/mnt/f/VLA_Resources/RoArm-M3-S/Official/firmware/RoArm-M3_example_20260701-extracted/RoArm-M3_example")
def digest(data):return hashlib.sha256(data).hexdigest()

def counts(gaps):
    return {str(limit):sum(0<=n<=limit for n in gaps) for limit in (10,25,50,100)}

def forward(w):
    # 本地官方示例的肩部参考平面。这里只以数学方式核对字段，不声称实机固件版本。
    b,s,e,t=w[:4]
    terms=[(236.82,30,s),(144.49,0,s+e),(171.67,13.69,s+e+t)]
    r=sum(a*sin(j)+d*cos(j) for a,d,j in terms)
    return [r*cos(b),r*sin(b),sum(a*cos(j)-d*sin(j) for a,d,j in terms)]

def data_check():
    cv2.setNumThreads(1)
    assert os.name!="nt" and __debug__
    log=read(DATA/"receiver.json")
    proof=read(DATA/"rx-proof.json")
    r=log["requests"]
    stats=read(OUT/"stats.json")
    raw=(DATA/"T1051.jsonl").read_bytes()
    lines=raw.splitlines(keepends=True)
    assert sha(SESSION/"handle.json")==sha(DATA/"receiver.json")==read(SESSION/"finished.json")["receiver_sha256"]
    assert log["attempts"]==log["closes"]==1 and log["opened"] and log["closed"] and not log["reason"]
    assert len(r)==len(lines)==log["write_calls"]==log["completed_writes"]==log["accepted"]<=26
    assert (DATA/"tx.bin").read_bytes()==b'{"T":105}\n'*len(r)
    assert digest(raw)==proof["sha256"]==log["raw_sha256"] and proof["roundtrip_verified"]
    assert sha(DATA/"rx.dpapi")==proof["sealed_sha256"]
    assert len(raw)==log["driver_delta"]["rx"]==proof["bytes"]==log["raw_size"]
    assert len(r)*10==log["driver_delta"]["tx"]==log["tx_bytes"]
    assert not any(log["driver_delta"][k] for k in ("overrun","overflow","frame","parity"))
    assert not log["serial_errors"] and not log["reader"]["errors"]
    assert log["motion_commands"]==log["torque_commands"]==log["action_targets"]==0
    assert log["rx06_pass"] and r[0]["slot"] is None and log["rx07_complete"]
    assert all(b["tx_ns"]-a["tx_ns"]>=95*MS and b["tx_ns"]>a["rx_ns"] for a,b in zip(r,r[1:]))
    assert sha(FW/"RoArm-M3_config.h")=="5054eca7fcaa4f48b3e0c676b4745e23a25dbed53c2f9d37c750ba5e6683303b"
    assert sha(FW/"RoArm-M3_module.h")=="6a4bfb29a3060f2387f7106547b0f598841ebe9051c017804a42344eb1b9aa18"
    csvrows=list(csv.DictReader((OUT/"joints.csv").open(encoding="utf-8-sig")))
    assert len(csvrows)==len(lines)
    keys={"T","x","y","z","tit","v",*"bsetrg",*("t"+a for a in "BSETRG"),*("torswitch"+a for a in "BSETRG")}
    tcp_errors=[]
    offsets=0
    for i,(line,req,c) in enumerate(zip(lines,r,csvrows)):
        assert req["index"]==i and req["rx_offset"]==offsets and req["rx_length"]==len(line) and line.endswith(b"\r\n")
        offsets+=len(line)
        pairs=json.loads(line,object_pairs_hook=list)
        d=dict(pairs)
        assert len(pairs)==len(d) and set(d)==keys and d["T"]==1051 and req["valid"]
        assert all(type(x) in (float,int) and math.isfinite(x) for x in d.values())
        p=req["decoded"]
        w=[d[k] for k in "bsetrg"]
        xyz=[d[k] for k in "xyz"]
        assert w==p["wire_rad"] and xyz==p["xyz_mm"] and [*w[:5],math.pi-w[5]]==p["q"]
        assert [float(c[k+"_mm"]) for k in "xyz"]==xyz
        assert [d["t"+k] for k in "BSETRG"]==p["loads"]==[int(c[f"J{j}_load"]) for j in range(1,7)]
        assert [d["torswitch"+k] for k in "BSETRG"]==p["torque"]==[int(c[f"J{j}_torque"]) for j in range(1,7)]==[1]*6
        assert [float(c[f"J{j}_rad"]) for j in range(1,7)]==p["q"]
        assert [float(c[f"J{j}_deg"]) for j in range(1,7)]==list(map(math.degrees,p["q"]))
        assert d["v"]/100==p["volts"]==float(c["volts"]) and 7<=p["volts"]<=12.6
        assert all(req[k]==int(c[k]) for k in ("tx_ns","rx_ns","write_end_ns","rx_utc_ns","tx_utc_ns"))
        assert req["tx_ns"]<=req["write_end_ns"]<=req["first_byte_ns"]<=req["rx_ns"]
        assert (req["rx_ns"]-req["tx_ns"])/MS==req["latency_ms"]
        assert c["action"]=="" and c["training_eligible"]=="False" and c["kind"]==REAL and c["valid"]=="True"
        assert p["action"] is None and not p["training_eligible"] and p["fresh"] is None
        tcp_errors.append(math.dist(forward(w),xyz))
    assert max(tcp_errors)<1e-5
    blocks=log["reader"]["blocks"]
    n=0
    for b in blocks:
        assert b["delivered"] and b["offset"]==n and b["rx_ns"]>=b["begin_ns"]
        n+=b["size"]
    assert n==len(raw)
    start=log["start_ns"]
    assert log["stop_ns"]-start==5*10**9
    slots=[json.loads(x) for x in (OUT/"sync.jsonl").read_bytes().splitlines()]
    frames=read(DATA/"camera.json")
    assert len(frames)==len(list((DATA/"source").glob("*.jpg")))==stats["source_frames"]
    assert len(slots)==25 and len({x["camera"]["seq"] for x in slots})==25
    assert len({x["seq"] for x in frames})==len(frames) and all(b["seq"]==a["seq"]+1 and b["camera_ns"]>a["camera_ns"] for a,b in zip(frames,frames[1:]))
    clock=read(DATA/"clock.json")["first"]
    luma=[];hashes={};coverage={};padding=Counter()
    for f in frames:
        assert f["camera_ns"]==f["qpc"]*10**9//clock["frequency"]+clock["offset_ns"]
        assert start<=f["camera_ns"]<start+5*10**9 and f["camera_ns"]<=f["read_ns"]
        jpg=(DATA/"source"/f'{f["seq"]:06d}.jpg').read_bytes()
        # DirectShow 的 MJPG 样本在 EOI 后可能补零对齐。保留这些字节做哈希，检查结束标记及尾部。
        eoi=jpg.rfind(b"\xff\xd9")
        assert eoi>=2 and len(jpg)==f["n"] and jpg.startswith(b"\xff\xd8")
        pad=jpg[eoi+2:]
        assert len(pad)<=7 and not any(pad)
        padding[len(pad)]+=1
        hashes[f["seq"]]=digest(jpg)
        im=cv2.imdecode(np.frombuffer(jpg,np.uint8),cv2.IMREAD_GRAYSCALE)
        assert im is not None and im.shape==(1080,1920)
        luma.append(float(im[4:1059,560:1888].mean()))
        coverage.setdefault((f["camera_ns"]-start)//PERIOD,[]).append(f)
    byslot={a["slot"]:a for a in r[1:]}
    skipped={s["slot"]:s for s in log["skipped"]}
    assert len(byslot)==len(r)-1 and set(byslot).isdisjoint(skipped)
    assert set(byslot)|set(skipped)==set(range(25))
    gaps=[];timechecks=[];grid=[]
    for i,s in enumerate(slots):
        assert s["slot"]==i and s["id"]==ID and s["kind"]==REAL
        assert s["action"] is None and s["action_targets"]==0 and not s["training_eligible"]
        assert s["physical_sync_ms"] is None and s["roi_xywh"]==[560,4,1328,1055]
        f=s["camera"]
        assert f in coverage[i] and digest((OUT/s["image"]).read_bytes())==hashes[f["seq"]]==s["image_sha256"]
        img=cv2.imdecode(np.frombuffer((OUT/s["image"]).read_bytes(),np.uint8),cv2.IMREAD_COLOR)
        valid,roi=cv2.imencode(".jpg",img[4:1059,560:1888],[cv2.IMWRITE_JPEG_QUALITY,93])
        assert valid and (OUT/s["roi"]).read_bytes()==roi.tobytes()
        t0=start+i*PERIOD
        if i in skipped:
            assert s["status"]=="NOT_SENT" and all(s[k] is None for k in ("tx_ns","rx_ns","state","paired_index","host_gap_ms"))
            assert f==min(coverage[i],key=lambda a:abs(a["camera_ns"]-t0-100*MS))
            prev=byslot[max(k for k in byslot if k<i)]
            t=skipped[i]["ns"]
            late=t-t0>15*MS
            soon=t-prev["tx_ns"]<95*MS
            assert late!=soon and prev["rx_ns"]<t0
            timechecks.append(dict(slot=i,why="OVER_15MS" if late else "BELOW_95MS",
              check_ns=t,late_ms=(t-t0)/MS,since_tx_ms=(t-prev["tx_ns"])/MS,reply_lead_ms=(t0-prev["rx_ns"])/MS))
        else:
            q=byslot[i]
            assert t0<=q["tx_ns"]<=q["rx_ns"]<t0+PERIOD
            assert s["state"]==q["decoded"] and s["paired_index"]==q["index"]
            assert all(s[k]==q[k] for k in ("tx_ns","rx_ns"))
            assert f==next(a for a in coverage[i] if a["camera_ns"]>=q["rx_ns"])
            gap=(f["camera_ns"]-q["rx_ns"])/MS
            assert 0<=gap<=100 and gap==s["host_gap_ms"]
            gaps.append(gap)
            grid.append(abs(f["camera_ns"]-t0-100*MS)/MS)
    assert len(gaps)==len(r)-1 and stats["pairs"]==counts(gaps)
    assert abs(float(np.mean(gaps))-stats["gap_ms"]["mean"])<1e-8
    m=Model(read(DATA/"model.json"))
    mats=m.fk(r[0]["decoded"]["q"])
    tcp=mats["hand_tcp"][:3,3]*1000
    shoulder=mats["link2"][:3,3]*1000
    diff=tcp-shoulder-xyz
    displayed=read(SESSION/"display.json")
    shown=[z["latest"]["joint"] for z in displayed if (z["latest"] or {}).get("joint")]
    assert shown and all(r[int(a["index"])]["decoded"]["wire_rad"]==a["wire_rad"] for a in shown)
    return dict(id=ID,kind=REAL,raw_sha256=digest(raw),rx_bytes=len(raw),tx_bytes=len(r)*10,
        opened=1,closed=1,serial_blocks=len(blocks),valid=len(r),frames=len(frames),distinct_hashes=len(set(hashes.values())),
        source_luma=distribution(luma),eoi_padding=dict(padding),selected=len(slots),roi_verified=len(slots),csv_rows=len(csvrows),
        no_reuse=True,planned_pairs=counts(gaps),rates_pct_per_valid={k:v*100/len(gaps) for k,v in counts(gaps).items()},
        on_grid_pairs=sum(n<=15 for n in grid),skip_counts=dict(Counter(s["why"] for s in timechecks)),
        min_prior_response_lead_ms=min((s["reply_lead_ms"] for s in timechecks),default=None),skip_detail=timechecks,
        reader_dispatch_ms=distribution([(b["dispatch_ns"]-b["rx_ns"])/MS for b in blocks]),
        example_fk_residual_max_mm=max(tcp_errors),firmware_math_mm=forward(w),urdf_world_mm=tcp.tolist(),
        shoulder_mm=shoulder.tolist(),urdf_shoulder_delta_mm=diff.tolist(),residual_mm=float(np.linalg.norm(diff)),
        heartbeat_joint_snapshots=len(shown),physical_sync=None,training_eligible=False,action_targets=0)
if __name__=="__main__":
    report=data_check()
    put(OUT/"independent.json",report)
    print({k:v for k,v in report.items() if k!="skip_detail"})
