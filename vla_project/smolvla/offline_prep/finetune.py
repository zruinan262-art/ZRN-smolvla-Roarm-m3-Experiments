"""001.4 只在 TRAIN_LOCAL 明确授权后运行。预检不加载任何训练循环。"""
from __future__ import annotations

import argparse
import gc
import json
import math
import os
from pathlib import Path
import random
import shutil
import signal
import time
import uuid

import numpy as np

from common import PROJECT, LOCK, FRONT, STATE, TASK, OUT, read, write, sha, inside, records
from protocol import CFG, require, Reject
from intake import safe_id
from train_gate import (TEMPLATE, TRAIN_RUNS, SOURCES, check_plan, real_dataset, validate_base,
                        offline_status, checkpoint_budget, recorded_step)


def append(run,row):
    # 每次优化写一条未平滑观测。step 0 只含基线、吞吐起点及验证指标。
    with (run/"metrics.jsonl").open("a",encoding="utf-8") as f:
        f.write(json.dumps(dict(kind="TRAIN_LOCAL",wall_time=time.time(),**row),allow_nan=False)+"\n")
        f.flush()
        os.fsync(f.fileno())


def verify_batch(model,sample,stats):
    import torch
    from precheck import inputs
    from model_core import CAM1, TOKENS, MASK, memory
    require(sample["task"]==TASK,"WRONG_LANGUAGE")
    model.policy.eval()
    with torch.no_grad():
        batch=inputs(model,sample)
        imgs,masks=model.policy.prepare_images(batch)
        require(len(imgs)==len(masks)==1 and bool(masks[0].all()) and
                batch[CAM1].shape==(1,3,256,256) and batch["action"].shape==(1,50,6) and
                batch["action_is_pad"].shape==(1,50) and batch[TOKENS].shape==batch[MASK].shape,"BATCH")
        for k in (STATE,"action"):
            expected=(sample[k].numpy()-np.asarray(stats[k]["mean"]))/(np.asarray(stats[k]["std"])+1e-8)
            require(np.allclose(batch[k][0].cpu().numpy(),expected,atol=2e-5,rtol=2e-5),"STATS_NOT_APPLIED")
        require(torch.allclose(model.post(batch["action"].clone())[0].cpu(),sample["action"],atol=2e-5),
                "POSTPROCESSOR")
        loss,_=model.policy.forward(batch)
        require(torch.isfinite(loss) and not loss.requires_grad,"NO_GRAD_PRECHECK")
    m=memory(model.policy)
    require(m["expert_only"]["trainable"]==m["defaults"]["trainable"]>0 and
            all(".lm_expert." in k for k,p in model.policy.named_parameters() if p.requires_grad),"EXPERT_ONLY")
    return dict(no_grad_loss=float(loss),task=sample["task"],parameters=m,mask=masks[0].tolist(),
        input_shapes={k:list(v.shape) for k,v in batch.items() if isinstance(v,torch.Tensor)},**LOCK)


def probe(model,point,seed):
    from model_core import batch_of,predict
    obs,row=point
    y,key=predict(model,batch_of(model,row[FRONT],row[STATE],row["task"]),seed)
    return dict(sample_id=obs["sample_id"],seed=seed,noise_sha256=key,prediction=y.tolist())


def probe_check(model,point,reference):
    actual=probe(model,point,reference["seed"])
    diff=float(np.max(abs(np.array(reference["prediction"])-np.array(actual["prediction"]))))
    require(actual["sample_id"]==reference["sample_id"] and actual["noise_sha256"]==reference["noise_sha256"]
            and diff<=1e-5,"RELOAD_MISMATCH")
    return diff


def paths(plan,parent,new_id):
    if not parent:
        return inside(TRAIN_RUNS/safe_id(plan["run_id"]),TRAIN_RUNS),None
    parent=inside(parent,TRAIN_RUNS)
    require(read(parent/"plan.json")==plan and (parent/"last.json").exists() and
            not (parent/"completed.json").exists(),"NOT_RESUMABLE")
    return inside(TRAIN_RUNS/safe_id(new_id),TRAIN_RUNS),parent


def run_local(run,parent,plan,root,base,reserve,start_expected):
    import torch
    from checkpoints import save,load,seed_all,optimizers,snapshot_rng,restore_rng
    from compare import selected_data
    from evaluate import score
    from model_core import local_policy
    from verify import native_data
    from precheck import inputs

    device=plan["device"]
    if device=="cuda":
        require(torch.version.cuda and torch.cuda.is_available(),"NO_CUDA_NO_FALLBACK")
        torch.cuda.reset_peak_memory_stats()
    seed_all(plan["seed"])
    train=native_data(root/"train")
    stats=read(root/"train/meta/stats.json")
    points=list(selected_data(root/"validation"))
    require(len(train)>0 and len(points)>0,"EMPTY_SPLIT")
    start,micro,best=0,0,None
    if parent is not None:
        model,state,opt,sch=load(parent/"last.json",device,resume=True,expected=plan)
        start=state["step"]
        require(start==start_expected and start<plan["max_steps"],"BUDGET_EXHAUSTED")
        micro=start*plan["accumulation"]
        best=state["best"]
        write(run/"parent.json",dict(run=str(parent),through=start,plan_sha256=sha(parent/"plan.json")))
        write(run/"best.json",read(parent/"best.json"))
        saved_rng=snapshot_rng(device)
        diag=verify_batch(model,train[0],stats)
        diag["resume_prediction_delta"]=probe_check(model,points[0],state["probe"])
        restore_rng(saved_rng)
        append(run,dict(step=start,micro_step=micro,saved_step=start,learning_rate=opt.param_groups[0]["lr"]))
    else:
        model=local_policy(base,device,stats=stats,expert_only=True,fp32=True)
        diag=verify_batch(model,train[0],stats)
        opt,sch=optimizers(model,plan)
    write(run/"batch_check.json",diag)
    params=[p for p in model.policy.parameters() if p.requires_grad]
    total=plan["max_steps"]
    seed=plan["seed"]
    require(all(p.dtype==torch.float32 for p in params),"EXPERT_DTYPE")
    require(all(p.grad is None for p in params),"NONEMPTY_START")
    start_wall=time.monotonic()
    if parent is None:
        baseline=score(model,points,plan["comparison_seeds"])
        write(run/"validation/000000.json",baseline)
        best=dict(step=0,mae=baseline["macro_mae"])
        save(run,model,opt,sch,plan,0,best,stats,probe(model,points[0],seed))
        append(run,dict(step=0,micro_step=0,validation_mae=best["mae"],learning_rate=plan["learning_rate"],saved_step=0))
    initial_hash=sha(recorded_step(run,0)/"expert.safetensors")
    for step in range(start+1,total+1):
        require(shutil.disk_usage(run).free>=CFG["minimum_free_bytes"]+(1300<<20),"LOW_DISK")
        model.policy.train(True)
        lr=opt.param_groups[0]["lr"]
        opt.zero_grad(set_to_none=True)
        t=time.perf_counter()
        value=0.0
        for _ in range(plan["accumulation"]):
            sample=train[random.randrange(len(train))]
            loss,_=model.policy.forward(inputs(model,sample))
            require(loss.requires_grad and bool(torch.isfinite(loss)),"NONFINITE_LOSS_OR_FROZEN")
            value+=float(loss.detach())/plan["accumulation"]
            (loss/plan["accumulation"]).backward()
            micro+=1
            del loss,sample
        norm=float(torch.nn.utils.clip_grad_norm_(params,plan["clip_grad_norm"],error_if_nonfinite=True))
        require(math.isfinite(norm) and norm>0,"NO_FINITE_GRADIENT")
        reserve(step)
        opt.step()
        sch.step()
        opt.zero_grad(set_to_none=True)
        require(all(bool(torch.isfinite(p).all()) for p in params),"NONFINITE_PARAMETER")
        if device=="cuda":
            torch.cuda.synchronize()
        elapsed=time.perf_counter()-t
        row=dict(step=step,micro_step=micro,loss=value,gradient_norm=norm,learning_rate=lr,
                 samples_per_second=plan["accumulation"]/elapsed,step_seconds=elapsed)
        if device=="cuda":
            row.update(vram_mib=torch.cuda.max_memory_allocated()/1024**2,
                       reserved_mib=torch.cuda.max_memory_reserved()/1024**2)
        if step%plan["save_every"]==0 or step==total:
            metrics=score(model,points,plan["comparison_seeds"])
            write(run/f"validation/{step:06d}.json",metrics)
            mae=metrics["macro_mae"]
            if mae<best["mae"]:
                best=dict(step=step,mae=mae)
            path=save(run,model,opt,sch,plan,step,best,stats,probe(model,points[0],seed))
            require(sha(path/"expert.safetensors")!=initial_hash,"NO_PARAMETER_CHANGE")
            row.update(saved_step=step,validation_mae=mae)
        append(run,row)
        print(json.dumps(row,allow_nan=False),flush=True)
    # 同一设备重新加载最后检查点，避免两份模型同时占显存。验证有状态 AdamW、调度器和固定噪声。
    del params,model,opt,sch
    gc.collect()
    if device=="cuda":
        torch.cuda.empty_cache()
    restored,state,opt,sch=load(run/"last.json",device,resume=True,expected=plan)
    require(state["step"]==total and sch.last_epoch==total and opt.state and
            all(int(x["step"])==total for x in opt.state.values()),"RESTORE_STATE")
    diff=probe_check(restored,points[0],state["probe"])
    rows=records(run/"metrics.jsonl")
    active=[r for r in rows if "loss" in r]
    require(len(active)==total-start and all(np.isfinite(r["loss"]) for r in active),"METRICS_GAP")
    proof=dict(kind="TRAIN_LOCAL",phase=plan["phase"],plan_sha256=sha(run/"plan.json"),step=total,
        parameter_change=True,reloaded=True,probe_max_abs_delta=diff,best=best,passed=True,device=device,
        optimizer_steps_in_invocation=total-start,micro_steps=micro,dataset_hash=plan["dataset_hash"],
        average_update_s=float(np.mean([x["step_seconds"] for x in active])),
        wall_s=time.monotonic()-start_wall,device_peak_mib=max((x.get("vram_mib",0) for x in active)) if device=="cuda" else "CPU",
        **LOCK)
    write(run/"completed.json",proof)
    print("已达到本次预算，停止。",run)


def authorized(args):
    require(args.mode=="TRAIN_LOCAL","NO_TRAIN_AUTHORIZATION")
    from update_budget import budget_session
    plan_file=inside(args.plan,PROJECT/"manifests")
    plan=check_plan(read(plan_file))
    require(plan_file==PROJECT/"manifests"/plan["run_id"]/"plan.json","CANONICAL_PLAN_REQUIRED")
    run,parent=paths(plan,args.parent,args.new_id)
    require(not run.exists(),"RUN_EXISTS")
    root=real_dataset(plan)
    base=validate_base(plan)
    require(shutil.disk_usage(PROJECT).free>checkpoint_budget(plan),"LOW_DISK")
    run.mkdir(parents=True)
    write(run/"plan.json",plan)
    def interrupt(signum,frame):
        raise KeyboardInterrupt
    signal.signal(signal.SIGTERM,interrupt)
    try:
        start=read(parent/"last.json")["step"] if parent is not None else 0
        with budget_session(plan_file,plan,start,resumed=parent is not None) as reserve:
            run_local(run,parent,plan,root,base,reserve,start)
    except BaseException as err:
        reason=str(err) if isinstance(err,Reject) else type(err).__name__
        if "out of memory" in str(err).lower() or "OutOfMemory" in reason:
            reason="OOM"
        last=read(run/"last.json")["step"] if (run/"last.json").is_file() else None
        ledger=plan_file.with_name("usage.json")
        try:
            used=read(ledger)["reserved_steps"]
        except (OSError,ValueError,KeyError,TypeError):
            used=None
        write(run/"stopped.json",dict(reason=reason,last_step=last,reserved_steps=used,
              can_resume_from_last=type(last) is int and last==used and last<plan["max_steps"],
              no_automatic_retry=True,**LOCK))
        raise


def main():
    p=argparse.ArgumentParser(description=__doc__)
    commands=p.add_subparsers(dest="cmd",required=True)
    commands.add_parser("preflight",help="只汇总 OFFLINE_PREP 证据，无优化")
    for name in ("train","resume"):
        q=commands.add_parser(name)
        q.add_argument("--mode",choices=["TRAIN_LOCAL"],required=True)
        q.add_argument("--plan",type=Path,required=True)
        q.set_defaults(parent=None,new_id=None)
        if name=="resume":
            q.add_argument("--parent",type=Path,required=True)
            q.add_argument("--new-id",required=True)
    args=p.parse_args()
    if args.cmd=="preflight":
        report=offline_status()
        print(json.dumps(report,ensure_ascii=False,indent=2))
        dest=OUT/"readiness.json"
        if not dest.exists():
            write(dest,report)
        return
    authorized(args)


if __name__=="__main__":
    main()
