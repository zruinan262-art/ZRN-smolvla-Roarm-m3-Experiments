"""002 · 从独立合成重采回合生成 LeRobot v3。002 有自己的参考轨迹来源，不伪造 001 手机事件。"""
from __future__ import annotations

from m2 import *
from shadow import SP,SD,PLAN,FILES,KEYS,reference
from drag_demo import sealed
from mock_axes import candidate, U
from protocol import Clock, physical, decode_tx, TX, processor, CFG
from sampling import stats, evaluate_feedback
from camera_mock import tcp
from compare import metrics
from audit import limits
from dataset_bridge import emit_precise
import math
import subprocess
import sys
import numpy as np


def label(write_event,receipt,review,k,expected,decided):
    """只从已通过审查的内存收据还原仿真目标，不允许输入反馈向量作为标签。"""
    check(write_event["transport"]=="MEMORY_ONLY" and write_event["real_tx"] is None and
          receipt["real_ack"] is None and all(x["kind"]==K and x["seq"]==k for x in [write_event,receipt,review]),
          "NO_MOCK_WRITE")
    check(review["verdict"]=="MOCK_ONLY" and review["moveit"]=="SAMPLED_CLEAR_DIAGNOSTIC"
          and review["real_motion_approved"] is False and review["clipped"] is False and
          all(review[x]==v for x,v in expected.items()),"NOT_REVIEWED")
    check(write_event["sent_counts"]==review["counts"] and
          write_event["mock_target_rad"]==review["canonical_rad"],"MUTATED_AFTER_REVIEW")
    send=write_event["mock_write_ns"]
    check(decided<review["checked_ns"]<=send and send-decided<=CFG["max_tx_delay_fraction"]*NS/20,
          "LATE_WRITE")
    status=receipt["mock_ack"]
    check(status in ("UNCONFIRMED","CONFIRMED") and
         ((status=="UNCONFIRMED" and receipt["mock_ack_ns"] is None) or
          (status=="CONFIRMED" and type(receipt["mock_ack_ns"]) is int and send<=receipt["mock_ack_ns"])),
         "INVALID_MOCK_RECEIPT")
    # 仅向复用的计数解码函数传入模拟计数。对象不保存为实机总线记录。
    tx=dict(kind=K,mock_only=True,source=TX,write_complete=True,seq=k,bounded_seq=k,ids=list(range(11,18)),
            bounded_counts=review["counts"],sent_counts=write_event["sent_counts"],sent_ns=send,
            ack=status,ack_ns=receipt["mock_ack_ns"],ack_seq=k if status=="CONFIRMED" else None)
    value=decode_tx(tx)
    check(np.max(np.abs(value.astype(float)-write_event["mock_target_rad"]))<2e-7,"COUNT_DECODING")
    return value


def inspect_shadow(folder):
    check(Path(folder)==SP and SP.resolve()==SP and not (SP/"intent.jsonl").exists(),"NO_PHONE_OR_REAL_SOURCE")
    original,src,path,orig_frames=reference()
    plan=read(PLAN)
    check(plan["committed_digest"]==sha(SP/"COMMITTED.json") and plan["kind"]==K and
          plan["id"]==SD.name and plan["training_eligible"] is False and
          plan["entries"]==[dict(split="train",path=str(SP))],"SHADOW_PLAN")
    digests=read(SP/"COMMITTED.json")
    check(set(digests)==set(FILES) and all(not (SP/p).is_symlink() and sha(SP/p)==d for p,d in digests.items()),
          "CORRUPT_SHADOW")
    meta=read(SP/"session.json")
    check(all(meta[k]==v for k,v in FLAGS.items()) and meta["schema"]=="m3s.shadow.v1"
          and meta["action_source"]=="MEMORY_ONLY" and meta["input_episode"]==original["episode"]
          and meta["input_sha256"]==original["manifest_sha256"] and meta["reviewed_sha256"]==sha(OUT/"motion-review.json")
          and meta["feedback_source"]=="SEPARATE_VIRTUAL_ENCODERS" and meta["intent_stream"] is None and
          meta["episode"]==SP.name and meta["task"]==TASK and meta["scene_result"]=="IN_LEFT" and
          meta["markers"]==read(OUT/"demo.json")["markers"] and meta["processor"]==processor() and
          meta["training_eligible"] is False and meta["fps"]==20,"SHADOW_SCOPE")
    logs={k:records(SP/(k+".jsonl")) for k in KEYS}
    n=len(src)
    check(all(len(v)==(0 if k.startswith("real_") else n) for k,v in logs.items()),"INCOMPLETE_CHANNEL")
    cam,ctrl=[Clock.fit(meta["anchors"][k]) for k in ("windows","controller")]
    proof=evaluate_feedback(logs["states"],meta["anchors"]["controller"],20,n)
    check(proof["uniform_usable"] and proof["fresh_frames"]==n,"REPLAY_FEEDBACK")
    frames=logs["frames"]
    hashes={r["sha256"] for r in frames}
    check(len(hashes)==n and not hashes & orig_frames,"REUSED_CAMERA")
    offset=0
    q=[];a=[];times=[];targets=logs["mock_writes"]
    with (SP/"frames.mjpg").open("rb") as f:
        for i,ticks in enumerate(path):
            all_rows=[logs[k][i] for k in KEYS if not k.startswith("real_")]
            point,proposal,review,tx,receipt,state,image=all_rows
            check(all(x["seq"]==i and x["kind"]==K for x in all_rows)
                  and image["camera"]["sample_sequence"]==i==state["sequence"] and
                  image["camera"]["stream_id"]=="shadow-front","TRACE_ORDER")
            check(image["offset"]==offset and image["length"]>0,"FRAME_GAP")
            offset+=len(jpeg(f,image))
            check(point==dict(kind=K,seq=i,source=original["episode"],sample=i,role="REFERENCE_ONLY",
                  intended_ticks=ticks),"SHADOW_REFERENCE")
            expected=candidate(ticks)
            check(all(proposal[key]==v for key,v in expected.items()),"PROPOSAL_DRIFT")
            dec=proposal["decided_ns"];send=tx["mock_write_ns"]
            check(dec==state["decision_ns"]==2*NS+i*NS//20 and state["axis_ns"][0]==state["controller_ns"],
                  "BAD_GRID")
            im=cam.map(image["camera"]["monotonic_ns"]);first=ctrl.map(state["controller_ns"])
            check(im==state["camera_host_ns"] and im+cam.bound_ns<=image["host_rx_ns"]<=dec-ctrl.bound_ns
                  and state["host_rx_ns"]<=dec-ctrl.bound_ns and
                  (not i or (im>times[-1]["exposure_ns"] and image["host_rx_ns"]>times[-1]["camera_rx_ns"]
                  and send>times[-1]["sent_host_ns"])),"OBSERVATION_ORDER")
            y=physical(state["positions_rad"],"wire_rad")
            check(np.max(abs(y.astype(float)-state["state_rad"]))<2e-7,"FEEDBACK_DOMAIN")
            q.append(y)
            a.append(label(tx,receipt,review,i,expected,dec))
            times.append(dict(k=i,image_index=i,state_index=i,frame_seq=i,state_seq=i,tx_seq=i,reference=i,
                        sent_host_ns=send,decision_host_ns=dec,ack=receipt["mock_ack"],source="MEMORY_ONLY",
                        state_device_ns=state["controller_ns"],camera_ns=image["camera"]["monotonic_ns"],
                        state_rx_ns=state["host_rx_ns"],camera_rx_ns=image["host_rx_ns"],exposure_ns=im,
                        image_sha256=image["sha256"],camera_age_ms=(dec-im)/MS,state_age_ms=(dec-first)/MS,
                        delta_ms=(im-first)/MS,action_delay_ms=(send-dec)/MS,
                        uncertainty_ms=(cam.bound_ns+ctrl.bound_ns)/MS))
        check(not f.read(1),"TRAILING_BYTES")
    lo,hi=limits()
    q,a=np.array(q),np.array(a)
    for values in (q,a):
        check(((lo<=values)&(values<=hi)).all() and np.isfinite(values).all() and
              abs(np.diff(values,axis=0)).max()<CFG["max_jump_rad"],"BOUNDS")
    check(not np.allclose(q,a,atol=1e-6) and not np.allclose(q[1:],a[:-1],atol=1e-6)
          and max(np.ptp(q[:20],axis=0))<.035 and max(np.ptp(q[-20:],axis=0))<.035,"DEGENERATE_STATE")
    for k,sign in (("close",-1),("release",1)):
        i=meta["markers"][k]
        check((a[i+10,5]-a[i-2,5])*sign>.02,"GRIPPER_PHASE")
    return dict(meta=meta,root=str(SP),frames=frames,manifest_sha256=plan["committed_digest"],
                timeline=times,state=q.tolist(),action=a.tolist(),feedback_quality=proof,
                clock=dict(windows=cam.summary(),controller=ctrl.summary()))


def verify_shadow():
    import verify
    from unittest.mock import patch
    # 单独进程仅将旧手机回合读取器替换为上面的严格合成读取器。原生数据校验和阈值完全复用。
    calls=[]
    def loader(folder):
        result=inspect_shadow(folder)
        calls.append(result)
        return result
    with patch.object(verify,"inspect_episode",loader):
        evidence=verify.verify(SD)
    check(evidence["passed"] and len(calls)==1 and not (SD/"READY.json").exists()
          and evidence["training_statistics"]=="TEST ONLY","SHADOW_READBACK")
    d=calls[0]
    rows=sorted(verify.rows_in(SD/"train/data"),key=lambda v:v["index"])
    receipts=records(SP/"mock_writes.jsonl")
    action=np.array([r["action"] for r in rows])
    actual=np.array([r["mock_target_rad"] for r in receipts])
    feedback=np.array([r[STATE] for r in rows])
    check(np.array_equal(action,actual.astype(np.float32)) and len(rows)==len(receipts),"WRITTEN_TARGET_MISMATCH")
    n=len(rows)
    point_error=[float(np.linalg.norm(tcp(q)-tcp(a))*1000) for q,a in zip(feedback,action)]
    raw_ref=np.array([r["state_rad"] for r in sealed(read(OUT/"drag.json"))[1]])
    cal=metrics(action,feedback,np.arange(n)/20)
    out=dict(**FLAGS,id=ID+"/DRAG-G",version=SD.name,independent_reader_pid=os.getpid(),
         episode=SP.name,reference_episode=d["meta"]["input_episode"],training_eligible=False,ready=False,
         route="SYNTHETIC_DRAG_TO_REVIEW_TO_VIRTUAL_FOLLOWER",actual_device_transmissions=0,
         feedback_quality=d["feedback_quality"],outcome="IN_LEFT_PROXY",events=d["meta"]["synthetic_events"],
         geometry_samples=d["meta"]["geometry_samples"],native=evidence["splits"][0],
         origin="MEMORY_ONLY",fresh_images_not_in_drag=n,phone_events=0,real_tracking_error="NOT_VERIFIED",
         mock_target_delta_max_rad=float(np.max(abs(actual-action))),observed_tracking_simulation=cal,
         simultaneous_feedback_diff_frames=int(np.sum(abs(feedback-action).max(1)>1e-7)),
         reference_smoothed_frames=int(np.sum(abs(raw_ref-action).max(1)>1e-7)),
         observation_to_current_mock_target_mm=stats(point_error),
         unconfirmed=sum(r["ack"]=="UNCONFIRMED" for r in d["timeline"]),
         verification_sha256=sha(SD/"verified.json"))
    if not (OUT/"shadow.json").exists():
        fresh(OUT/"shadow.json",out)
    print("VERIFIED VIRTUAL ONLY",n,out["simultaneous_feedback_diff_frames"],
          out["reference_smoothed_frames"],out["observation_to_current_mock_target_mm"],flush=True)


def convert():
    guard_free()
    check(not SD.exists(),"VERSION_EXISTS")
    item=inspect_shadow(SP)
    SD.mkdir(parents=True)
    try:
        fresh(SD/"conversion.json",dict(**FLAGS,id=ID,version=SD.name,source=str(PLAN),splits=["train"],
              plan_sha256=sha(PLAN),training_eligible=False,scope="SIMULATED_ONLY"))
        emit_precise(SD,item)
        subprocess.run([sys.executable,"-B",str(Path(__file__).resolve()),"verify"],check=True)
        check(read(OUT/"shadow.json")["independent_reader_pid"]!=os.getpid(),"INDEPENDENT_READER_REQUIRED")
    except BaseException as e:
        fresh(SD/"REJECTED.json",dict(**FLAGS,passed=False,reason=str(e)[:210]))
        raise


if __name__=="__main__":
    check(sys.argv[1:] in ([],["verify"]),"VIRTUAL_ONLY")
    (verify_shadow if sys.argv[1:] else convert)()
