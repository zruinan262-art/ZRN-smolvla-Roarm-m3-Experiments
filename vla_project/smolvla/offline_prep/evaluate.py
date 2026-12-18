"""001.4 固定观测、固定噪声的独立离线评测。训练只调用 validation，不读取测试样本。"""
from __future__ import annotations

import argparse
from collections import Counter
from pathlib import Path
import uuid

import numpy as np

from common import FRONT, STATE, LOCK, PROJECT, NAMES, read, sha, write, inside
from protocol import require, CFG
from train_gate import TRAIN_RUNS, check_plan, real_dataset, recorded_step
from compare import selected_data, metrics


def score(model,points,seeds):
    from model_core import predict, batch_of
    items=[]
    for point,row in points:
        for seed in seeds:
            batch=batch_of(model,row[FRONT],row[STATE],row["task"])
            block,key=predict(model,batch,seed)
            y=block[:len(point["times"])]
            result=metrics(point["target"],y,point["times"])
            items.append(dict(sample_id=point["sample_id"],phase=point["phase"],seed=seed,noise_sha256=key,
                              image_sha256=point["image_sha256"],rgb_sha256=point["rgb_sha256"],**result))
    require(len(items)>0 and len(set(seeds))==len(seeds)>=2,"NO_EVALUATION_POINTS")
    # 先逐观测在有效区间内求指标，再对每个阶段和种子等权平均。平局保留较早版本。
    by_seed=np.asarray([np.mean([r["mae"] for r in items if r["seed"]==s],axis=0) for s in seeds])
    ma=float(by_seed.mean())
    require(np.isfinite(ma),"NONFINITE_VALIDATION")
    events={}
    for label in ("close","release"):
        rows=[i["events"][label] for i in items]
        errors=[q["error_ms"] for q in rows if q["status"]=="MATCHED"]
        events[label]=dict(Counter(q["status"] for q in rows))
        if errors:
            events[label].update(signed_ms=float(np.mean(errors)),absolute_ms=float(np.mean(np.abs(errors))))
    return dict(macro_mae=ma,seeds=seeds,axis=NAMES,per_seed_axis_mae=by_seed.tolist(),
        per_axis_mae=by_seed.mean(0).tolist(),mae_std_across_seeds=by_seed.std(0).tolist(),
        macro_std_across_seeds=float(by_seed.mean(1).std()),events=events,
        mean_per_observation_rmse=np.mean([r["rmse"] for r in items],axis=0).tolist(),
        mean_endpoint_abs_rad=np.mean([r["endpoint_abs_rad"] for r in items],axis=0).tolist(),
        samples=items,nonfinite=0,rule="min validation macro_mae, earlier step wins ties",**LOCK)


def evaluate(run,split,step):
    from checkpoints import load
    run=inside(run,TRAIN_RUNS)
    config=check_plan(read(run/"plan.json"))
    dataset=real_dataset(config)
    if split=="test":
        require(step=="best" and config["phase"]=="formal" and read(run/"completed.json")["passed"] is True,
                "FINAL_SELECTION_REQUIRED")
    if step=="best":
        step=read(run/"best.json")["step"]
    step=int(step)
    require(0<=step<=config["max_steps"],"STEP")
    checkpoint=recorded_step(run,step)
    if split=="test":
        require(sha(checkpoint/"hashes.json")==read(run/"best.json")["hashes_sha256"],"BEST_CHANGED")
    model,state=load(checkpoint,"cpu",expected=config)
    result=score(model,selected_data(dataset/split),config["comparison_seeds"])
    dest=PROJECT/"reports/evaluation"/run.name/(split+"-"+uuid.uuid4().hex[:10]+".json")
    write(dest,dict(source="OFFLINE_PREDICTION",split=split,step=step,dataset_hash=config["dataset_hash"],
                    checkpoint_sha256=sha(checkpoint/"hashes.json"),**result))
    print(dest)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run",type=Path,required=True)
    parser.add_argument("--mode",choices=["REPLAY"],required=True)
    parser.add_argument("--split",choices=["validation","test"],default="validation")
    parser.add_argument("--step",default="best")
    args=parser.parse_args()
    evaluate(args.run,args.split,args.step)
