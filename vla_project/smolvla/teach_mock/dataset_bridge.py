"""复用 001 的原生写入和独立质检。此入口只接受固定的 002 仿真域，不创建 READY。"""
from __future__ import annotations

from m2 import *
from mock_axes import candidate,rad,U,advance,START
from course import EXTRA, FPS, schedule
from protocol import decode_tx, physical
import numpy as np
import subprocess
import sys
import cv2

cv2.setNumThreads(1)


def provenance():
    proof=read(OUT/"demo.json")
    plan=read(RAW/"plan.json")
    check(proof["kind"]==plan["kind"]==K and plan["training_eligible"] is False and plan["id"]==RUN
          and proof["plan_sha256"]==sha(RAW/"plan.json") and
          plan["entries"]==[{"split":"train","path":str(EP)}],"SYNTHETIC_ONLY")
    check(plan["auxiliary_sha256"]==sha(EP/"mock_integrity.json"),"MOCK_DIGEST")
    hashes=read(EP/"mock_integrity.json")
    check(set(hashes)=={"COMMITTED.json",*(x+".jsonl" for x in EXTRA)},"MOCK_FILES")
    for name,value in hashes.items():
        path=inside(EP/name,EP)
        check(not path.is_symlink() and sha(path)==value,"MOCK_FILE_CHANGED")
    for name in ("real_writes","real_ack","real_feedback"):
        check((EP/(name+".jsonl")).stat().st_size==0,"REAL_DATA_FORBIDDEN")
    keys=("intent","operator","computed","approved","mock_writes","mock_receipts","targets","states","world","sensors")
    raw={name:records(EP/(name+".jsonl")) for name in keys}
    prog,marks=schedule()
    check(all(len(v)==proof["frames"]==len(prog) for v in raw.values()),"TRACE_LENGTH")
    previous=list(START)
    for i,(event,axis,direction) in enumerate(prog):
        intent,op,proposal,safe,mem,ack,tx,st,sim,details=[raw[name][i] for name in keys]
        check(all(r["seq"]==i and r["kind"]==K for r in (intent,op,proposal,safe,mem,ack,tx,st,sim))
              and details["kind"]==K and details["sequence"]==i,"TRACE_KEY")
        check(all(op[k]==v for k,v in intent.items()) and [event,axis,direction]==[op["event"],op["axis"],op["direction"]]
              and tx["intent_seq"]==i and op["host_rx_ns"]<proposal["decision_ns"]<safe["checked_ns"]
              <mem["mock_write_ns"]==tx["sent_ns"]-8*NS,"TRACE_CAUSALITY")
        ticks=advance(previous,axis,direction,op["gear"],FPS) if direction else previous.copy()
        expected=candidate(ticks)
        check(all(safe[k]==proposal[k]==v for k,v in expected.items()) and not safe["clipped"] and
              proposal["previous"]==rad(previous) and safe["moveit"]=="SAMPLED_CLEAR_DIAGNOSTIC","MOCK_APPROVAL")
        check(mem["real_tx"] is None and ack["real_ack"] is None and tx["mock_only"] is True and
              mem["transport"]=="MEMORY_ONLY" and mem["sent_counts"]==tx["sent_counts"]==safe["counts"] and
              mem["mock_target_rad"]==expected["canonical_rad"]==sim["action_rad"] and
              ack["mock_ack"]==tx["ack"] and (ack["mock_ack_ns"] is None and tx["ack"]=="UNCONFIRMED"
              or ack["mock_ack_ns"] is not None and ack["mock_ack_ns"]+8*NS==tx["ack_ns"]),"MOCK_RECEIPT")
        check(np.allclose(sim["state_rad"],physical(st["positions_rad"],"wire_rad"),atol=2e-7,rtol=0)
              and np.allclose(sim["action_rad"],decode_tx(tx),atol=2e-7,rtol=0),"DOMAIN")
        previous=ticks
    return proof,plan


def verify_mock():
    from verify import verify,rows_in
    proof,plan=provenance()
    result=verify(DS)
    check(result["passed"] and result["kind"]==K and result["training_statistics"]=="TEST ONLY"
          and not (DS/"READY.json").exists() and len(result["splits"])==1,"NO_PROMOTION")
    pairs=list(zip(records(EP/"mock_writes.jsonl"),rows_in(DS/"train/data"),strict=True))
    delta=max(max(abs(x-y) for x,y in zip(a["mock_target_rad"],b["action"],strict=True)) for a,b in pairs)
    check(delta<2e-7 and len(pairs)==proof["frames"],"PARQUET_ACTION_NOT_MOCK_WRITE")
    statistics=read(DS/"train/meta/stats.json")
    err={}
    for key in (STATE,"action"):
        a=np.array([b[key] for _,b in pairs],np.float64)
        diff=float(np.max(abs(a.std(0)-np.array(statistics[key]["std"]))))
        check(diff<1e-7,"STD_REF")
        err[key]=diff
    unchanged=None
    if (FIRST_DS/"REJECTED.json").is_file():
        before=sorted(rows_in(FIRST_DS/"train/data"), key=lambda x:x["index"])
        unchanged=all(all(a[k]==b[k] for k in ("frame_index","timestamp",STATE,"action"))
                      for a,(_,b) in zip(before,pairs,strict=True))
        check(unchanged,"LABELS_CHANGED")
    report=dict(**FLAGS,id=ID+".3",process=os.getpid(),native_retry_labels_unchanged=unchanged,
                std_abs_max=err,version=DS.name,full_trace_count=len(pairs),source="MEMORY_ONLY",
             training_eligible=False,ready=False,max_abs_delta_rad=delta,split=result["splits"][0],
             verification_sha256=sha(DS/"verified.json"),reviewed=True)
    if not (OUT/"dataset.json").exists():
        fresh(OUT/"dataset.json",report)
    print("VERIFIED",len(pairs),delta,flush=True)


def emit_precise(dest,item):
    import export
    # LeRobot 0.6.2 的 E[X²]-E[X]² 在长回合容易消差。仅在当前进程统计调用的副本上提升精度，
    # 原生 Writer 的帧、Parquet、视频、索引、处理器及独立 verify 全部不变。
    from lerobot.datasets import dataset_writer
    from unittest.mock import patch
    original=dataset_writer.compute_episode_stats
    def precise(episode_data,features,*args,**kwargs):
        data=episode_data.copy()
        for key in (STATE,"action"):
            check(data[key].dtype==np.float32,"SOURCE_FLOAT32")
            data[key]=data[key].astype(np.float64)
        return original(data,features,*args,**kwargs)
    with patch.object(dataset_writer,"compute_episode_stats",precise):
        export.emit(dest/"train","train",[item],K)


def convert():
    import export
    proof,plan=provenance()
    check(not DS.exists(),"PRESERVE_DATASET")
    new_plan=RAW/"plan-v2.json"
    version_plan=dict(plan,id=DS.name,source_plan_sha256=sha(RAW/"plan.json"),
                      stats_precision="fp64 accumulator on fp32 state/action")
    if new_plan.is_file():
        check(read(new_plan)==version_plan,"PLAN_CHANGED")
    else:
        fresh(new_plan,version_plan)
    guard_free()
    DS.mkdir(parents=True)
    try:
        samples=export.prepare(version_plan)
        check(len(samples)==1 and samples[0][0]=="train","NO_COPIED_SPLITS")
        fresh(DS/"conversion.json",dict(id=ID,kind=K,version=DS.name,source=str(new_plan),
              plan_sha256=sha(new_plan),splits=["train"],training_eligible=False,**LOCK))
        emit_precise(DS,samples[0][1])
        # 不使用 001 入口内固定的工程根。新进程只认 002 的合成目录，再次核对从按键到 Parquet 的每一个序号。
        subprocess.run([sys.executable,"-B",str(Path(__file__).resolve()),"verify"],check=True)
        check((DS/"verified.json").is_file() and read(OUT/"dataset.json")["process"]!=os.getpid(),
              "INDEPENDENT_READBACK_REQUIRED")
        print("CONVERTED",DS)
    except BaseException as e:
        fresh(DS/"REJECTED.json",dict(**FLAGS,passed=False,reason=str(e)[:200]))
        raise


if __name__=="__main__":
    check(len(sys.argv)==2 and sys.argv[1] in ("verify","convert"),"ONLY_MOCK_DATASET")
    (convert if sys.argv[1]=="convert" else verify_mock)()
