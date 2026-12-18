"""001.4 已有迁移基线 + 隔离合成样本的单批无梯度预检。禁止反向和更新。"""
from __future__ import annotations
import argparse
import gc
from pathlib import Path
import time
import uuid

import numpy as np
import torch

from common import ID, OUT, PROJECT, FRONT, STATE, TASK, LOCK, RUN, read, write, sha
from protocol import SYN, require, processor
from model_core import local_policy, batch_of, CAM1, TOKENS, MASK, CANDY, BASELINE, memory, predict
from verify import native_data, dataset_hashes
from checkpoints import seed_all, save, load, optimizers


def inputs(model,sample):
    return batch_of(model,sample[FRONT],sample[STATE],sample["task"],sample["action"],sample["action_is_pad"])


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fp32",action="store_true",help="只验 FP32 副本的前向与恢复，不反向")
    args=parser.parse_args()
    report=OUT/("preflight-fp32.json" if args.fp32 else "preflight.json")
    require(not report.exists(),"USE_NEW_RUN_ID")
    version=PROJECT/"datasets"/SYN/"check20-v2"
    proof=read(version/"verified.json")
    require(proof["kind"]==SYN and proof["hashes"]==dataset_hashes(version) and
            not (version/"READY.json").exists(),"SYNTHETIC_ISOLATION")
    seed_all(42)
    run=PROJECT/"runs"/SYN/(RUN+"-precheck-"+uuid.uuid4().hex[:6])
    run.mkdir(parents=True)
    stats=read(version/"train/meta/stats.json")
    sample=native_data(version/"train")[31]
    print("LOADED",sample["task"],sample["action"].shape,run,flush=True)
    trace=read(OUT/"trace/summary.json")
    require(sha(CANDY/"model.safetensors")==trace["weight_sha256"],"MODEL_DIGEST")
    model=local_policy(CANDY,"cpu",stats=stats,expert_only=True,fp32=args.fp32)
    config=dict(kind=SYN,fp32=args.fp32,version=str(version),base_sha256=trace["weight_sha256"],seed=42,
        dataset_hash=sha(version/"verified.json"),learning_rate=1e-5,max_steps=0,device="cpu",updates_authorized=False)
    # 零更新路径只建空优化器状态，不调用 optimizer.step 或 backward。
    opt,sch=optimizers(model,config)
    require(not opt.state,"OPTIMIZER_NOT_EMPTY")
    measures=memory(model.policy)
    with torch.no_grad():
        t=time.perf_counter()
        batch=inputs(model,sample)
        imgs,masks=model.policy.prepare_images(batch)
        require(len(imgs)==len(masks)==1 and bool(masks[0].all()),"FRONT_MASK")
        for key in [STATE,"action"]:
            original=sample[key].numpy()
            expected=(original-np.array(stats[key]["mean"]))/(np.array(stats[key]["std"])+1e-8)
            require(np.allclose(batch[key][0].numpy(),expected,atol=2e-5),"WRONG_TRAIN_STATS")
        require(batch["action"].shape==(1,50,6) and batch["action_is_pad"].shape==(1,50),"ACTION_DIM")
        restored=model.post(batch["action"].clone())
        require(torch.allclose(restored[0],sample["action"],atol=2e-5),"POSTPROCESSOR")
        loss,details=model.policy.forward(batch)
        require(torch.isfinite(loss) and not loss.requires_grad and all(p.grad is None for p in model.policy.parameters()),
                "GRADIENT_OR_LOSS")
        seconds=time.perf_counter()-t
        y,key=predict(model,batch_of(model,sample[FRONT],sample[STATE]),42)
        print("BATCH_OK",float(loss),seconds,y.shape,flush=True)
        example=dict(index=31,seed=42,noise_sha256=key,prediction=y.tolist())
        metrics=dict(loss_diagnostic=float(loss),seconds=seconds,shapes={k:list(v.shape) for k,v in batch.items()
            if isinstance(v,torch.Tensor)},camera_count=len(imgs),mask=masks[0].tolist(),parameters=measures,
            output_shape=list(y.shape),normalization_source="SYNTHETIC_TEST/train",task=sample["task"])
    checkpoint=save(run,model,opt,sch,config,0,None,stats,example)
    rnd=[torch.rand(4).tolist(),np.random.random(4).tolist()]
    del model,opt,sch,batch,imgs,masks
    gc.collect()
    print("SAVED_NO_UPDATES",checkpoint,flush=True)
    again,state,oo,ss=load(run/"last.json","cpu",resume=True,expected=config)
    require(not oo.state and state["step"]==0 and rnd==[torch.rand(4).tolist(),np.random.random(4).tolist()],
            "RNG_OR_OPTIMIZER_RESTORE")
    with torch.no_grad():
        two,key2=predict(again,batch_of(again,sample[FRONT],sample[STATE]),42)
    delta=float(abs(y-two).max())
    require(key==key2 and np.allclose(y,two,atol=1e-6,rtol=1e-6),"RELOAD_PREDICTION")
    write(report,dict(id=ID,**LOCK,kind=SYN,fp32=args.fp32,model="third-party isolated diagnostic",
         run=str(run),checkpoint_sha256=sha(checkpoint/"hashes.json"),step=0,weight_updates=0,
         synthetic_only=True,train_ready=False,local_base_present=(BASELINE/"model.safetensors").is_file(),
         real_validation_samples=0,normalization_and_task_verified=True,scheduler_epoch=ss.last_epoch,
         rng_restored=True,optimizer_state="empty, zero updates",probe_max_abs_delta=delta,**metrics))
    print("PASS_NO_UPDATES",delta,flush=True)


if __name__=="__main__":
    main()
