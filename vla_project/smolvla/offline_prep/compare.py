"""001.5 同一帧、同一噪声、同一物理尺度的离线比较。绝不向未对齐的观测补标签。"""
from __future__ import annotations

import argparse
from collections import defaultdict
import gc
from pathlib import Path
import uuid

import numpy as np

from common import PROJECT, OUT, ID, FRONT, STATE, LOCK, NAMES, TASK, NS, write, read, sha, digest, inside
from protocol import SYN, REAL, CFG, DTYPE, processor, require

PHASES={"approach":"接近","close":"闭合前","lift":"抬升","over_basket":"入筐前","release":"释放前"}


def validate(doc):
    require(doc["schema"]=="m3s.compare.v1" and doc["source"] in (SYN,"OFFLINE_PREDICTION"),"SCHEMA")
    require(all(isinstance(doc[k],str) and 0<len(doc[k].strip())<=1500 for k in ("sample_id","task","phase"))
            and doc["task"]==TASK and doc["fps"] in (10,20) and doc["units"]==["rad"]*6,"FIELDS")
    target=np.asarray(doc["target"],float)
    n=len(target)
    require(1<=n<=50 and target.shape==(n,6) and np.isfinite(target).all(),"TARGET")
    require(len(doc["checkpoints"])>=2 and doc["checkpoints"][0]["step"]==0, "NO_REAL_COMPARISON")
    previous=-1
    for ck in doc["checkpoints"]:
        pred=np.asarray(ck["pred"],float)
        require(type(ck["step"]) is int and ck["step"]>previous and pred.shape==target.shape and
                np.isfinite(pred).all() and np.max(abs(pred))<1e8,"BAD_PREDICTION")
        previous=ck["step"]
    if "state" in doc:
        v=np.asarray(doc["state"],float)
        require(v.shape==(6,) and np.isfinite(v).all(),"STATE")
    return True


def event_time(a,times,closing):
    # J6 的规范值越大代表越张开。门限是离线代理事件，不据此认定接触、物理抓起或成功。
    x=np.asarray(a)[:,5]
    thresh=CFG["event_threshold_rad"]
    before=x>thresh
    cross=before[:-1]&~before[1:] if closing else ~before[:-1]&before[1:]
    hits=np.flatnonzero(cross)
    return float(times[hits[0]+1]) if hits.size else None


def metrics(target,pred,times):
    target=np.asarray(target,float)
    pred=np.asarray(pred,float)
    times=np.asarray(times,float)
    require(pred.shape==target.shape==(len(times),6) and len(times)>0 and (np.diff(times)>0).all() and
            np.isfinite(target).all() and np.isfinite(pred).all() and np.isfinite(times).all(),"NONFINITE_OR_TIME")
    diff=pred-target
    events={}
    for label,closing in [("close",True),("release",False)]:
        ref=event_time(target,times,closing)
        got=event_time(pred,times,closing)
        events[label]={"status":"NO_TARGET_EVENT" if ref is None else "MISSED" if got is None else "MATCHED"}
        if ref is not None and got is not None:
            events[label]["error_ms"]=round(1000*(got-ref),4)
        if ref is None and got is not None:
            events[label]["status"]="EXTRA"
    return dict(mae=np.abs(diff).mean(0).tolist(),rmse=np.sqrt((diff**2).mean(0)).tolist(),
                endpoint_abs_rad=abs(diff[-1]).tolist(),minimum=pred.min(0).tolist(),maximum=pred.max(0).tolist(),
                valid=len(times),nonfinite=0,event_threshold_rad=CFG["event_threshold_rad"],events=events,
                macro_mae=float(np.abs(diff).mean()))


def selected_indices(folder):
    """每回合固定五个时点。动作标签使用当前决策及其后有效部分，不包含下一回合。"""
    prov=read(folder/"provenance.json")
    require(prov["split"] in ("validation","test") and prov["processor"]==processor(),"WRONG_SPLIT")
    offset=0
    for entry in prov["episodes"]:
        key=entry["episode"]
        timing=read(folder/"timing"/(key+".json"))["timeline"]
        n=len(timing)
        for stage,name in PHASES.items():
            k=entry["markers"][stage]-(1 if stage in ("close","over_basket","release") else 0)
            require(0<=k<n,"PHASE")
            span=timing[k:k+50]
            yield dict(sample_id=f"{key}-{stage}",episode=key,phase=name,frame=k,index=offset+k,
                  image_sha256=timing[k]["image_sha256"],raw_path=entry["source"],
                  times=[(a["decision_host_ns"]-span[0]["decision_host_ns"])/NS for a in span])
        offset+=n


def selected_data(folder):
    from verify import native_data,rows_in
    ds=native_data(folder)
    rows=sorted(rows_in(folder/"data"),key=lambda x:x["index"])
    for point in selected_indices(folder):
        k=point["index"]
        row=ds[k]
        valid=int((~row["action_is_pad"]).sum().item())
        require(len(point["times"])==valid and row["task"]==TASK,"TIME_OR_PADDING")
        point["target"]=row["action"][:valid].numpy().tolist()
        point["feedback"]=[r[STATE] for r in rows[k:k+valid]]
        point["state"]=row[STATE].numpy().tolist()
        point["rgb_sha256"]=digest(row[FRONT].numpy().tobytes())
        yield point,row


def doc_for(point,spans,fps,source):
    d=dict(schema="m3s.compare.v1",source=source,sample_id=point["sample_id"],task=TASK,
           phase=point["phase"],fps=fps,units=["rad"]*6,target=point["target"],state=point["state"],
           checkpoints=[dict(step=i,pred=a) for i,a in sorted(spans.items())],
           feedback=point["feedback"],dt_s=point["times"],joint_order=NAMES)
    validate(d)
    require(len(d["feedback"])==len(d["target"]) and np.isfinite(d["feedback"]).all(),"FEEDBACK")
    return d


def write_output(folder,point,spans,provenance,source,fps):
    doc=doc_for(point,spans,fps,source)
    file=folder/(point["sample_id"]+".json")
    require(not file.exists(),"DUPLICATE_SAMPLE")
    results={str(step):metrics(point["target"],p,point["times"]) for step,p in spans.items()}
    write(folder.parent/"lineage"/folder.name/(point["sample_id"]+".json"),
          dict(id=ID,source=source,sample=point,meta=provenance,metrics=results,**LOCK))
    write(file,doc)
    return results


def synthetic():
    """公式曲线仅供测试交互、有效步和 JSON 导入。没有模型拟合，也没有与真实数据混合。"""
    from verify import rows_in
    folder=PROJECT/"datasets"/SYN/"check20-v2/validation"
    require(read(folder/"provenance.json")["kind"]==SYN,"FIXTURE_ONLY")
    rows=sorted(rows_in(folder/"data"),key=lambda x:x["index"])
    root=OUT/SYN/"comparison"
    all_results={}
    for point in selected_indices(folder):
        k=point["index"]
        span=rows[k:k+len(point["times"])]
        point.update(target=[x["action"] for x in span],state=span[0][STATE],feedback=[x[STATE] for x in span])
        a=np.array(point["target"])
        versions={}
        for step,delay,scale in [(0,5,.065),(10,1,.018),(20,3,.027)]:
            pred=a[np.maximum(0,np.arange(len(a))-delay)]+scale*np.cos(np.arange(len(a))[:,None]/6+np.arange(6))
            versions[step]=pred.tolist()
        all_results[point["sample_id"]]=write_output(root,point,versions,
            {"source":"analytic test curves","trained":False},SYN,20)
    write(OUT/SYN/"comparison-test.json",dict(kind=SYN,**LOCK,samples=all_results))
    print(root,len(all_results))


def compare(run,steps,seeds):
    """同一验证样本、同一 RNG 种子、每个 checkpoint 都重置队列。一次只驻留一个模型。"""
    from checkpoints import load
    from model_core import predict,batch_of
    from train_gate import real_dataset, recorded_step, check_plan
    run=inside(run,PROJECT/"runs/TRAIN_LOCAL")
    config=check_plan(read(run/"plan.json"))
    dataset=real_dataset(config)
    require(len(steps)>1 and steps[0]==0 and sorted(set(steps))==steps and len(set(seeds))>=2, "CHECKPOINTS_OR_SEEDS")
    points=list(selected_data(dataset/"validation"))
    fps=read(dataset/"validation/meta/info.json")["fps"]
    grouped=defaultdict(dict)
    noise={}
    line={}
    for step in steps:
        path=recorded_step(run,step)
        bundle,state=load(path,"cpu",expected=config)
        require(state["step"]==step and bundle.policy.config.chunk_size==50,"MISMATCH_STEP")
        line[str(step)]=dict(checkpoint=str(path),sha256=sha(path/"hashes.json"),
                             base_sha256=state["base_sha256"],stats=sha(path/"train_stats.json"))
        for point,row in points:
            for seed in seeds:
                a,key=predict(bundle,batch_of(bundle,row[FRONT],row[STATE],row["task"]),seed)
                name=(point["sample_id"],seed)
                require(noise.setdefault(name,key)==key,"NOISE_CHANGED")
                grouped[name][step]=a[:len(point["times"])].tolist()
        del bundle
        gc.collect()
    # 所有版本均已取得有限预测后才能写正式对照文件。
    output=PROJECT/"reports/comparison"/(run.name+"-"+uuid.uuid4().hex[:8])
    results=[]
    for point,_ in points:
        for seed in seeds:
            key=(point["sample_id"],seed)
            clone=dict(point,sample_id=point["sample_id"]+f"-seed{seed}")
            r=write_output(output,clone,grouped[key],dict(checkpoints=line,seed=seed,
                noise_sha256=noise[key],processor=processor(),domain=DTYPE,dataset_sha256=config["dataset_hash"]),
                "OFFLINE_PREDICTION",fps)
            results.append((point["sample_id"],seed,r))
    spread={}
    for step in steps:
        one=[np.mean([m[str(step)]["macro_mae"] for _,s,m in results if seed==s]) for seed in seeds]
        spread[str(step)]={"mean_rad":float(np.mean(one)),"std_across_seeds_rad":float(np.std(one)),
                           "per_seed_rad":np.asarray(one).tolist()}
    write(output.parent/"lineage"/output.name/"summary.json",dict(**LOCK,seeds=seeds,metrics=spread))
    print(output)
    return output


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--synthetic",action="store_true")
    p.add_argument("--mode",choices=["REPLAY"])
    p.add_argument("--run",type=Path)
    p.add_argument("--steps",type=int,nargs="+")
    a=p.parse_args()
    if a.synthetic and not a.mode and not a.run:
        synthetic()
    elif not a.synthetic and a.mode and a.run and a.steps:
        compare(a.run,a.steps,CFG["default_seeds"])
    else:
        p.error("仅测试用 --synthetic。真实对照须另行获得 REPLAY 授权、版本和步数。")
