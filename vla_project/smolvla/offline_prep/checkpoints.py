"""001.4 原子检查点。冻结基座只记录来源和哈希，单独保存动作专家与配套处理器。"""
from __future__ import annotations

import json
import os
from pathlib import Path
import random
import shutil
import uuid

import numpy as np
import torch
from safetensors.torch import save_file, load_file

from common import PROJECT, ID, LOCK, write, read, sha, inside
from model_core import local_policy
from protocol import require, CFG, processor


def seed_all(seed):
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)


def bundle_files(folder):
    return {str(p.relative_to(folder)):sha(p) for p in sorted(folder.rglob("*"))
            if p.is_file() and p.name!="hashes.json"}


def snapshot_rng(device):
    alg,keys,pos,g,cache=np.random.get_state()
    return dict(python=random.getstate(),numpy=(alg,keys.tolist(),pos,g,cache),
                torch=torch.get_rng_state(),cuda=torch.cuda.get_rng_state_all() if device=="cuda" else [])


def restore_rng(data):
    random.setstate(data["python"])
    alg,keys,pos,g,cache=data["numpy"]
    np.random.set_state((alg,np.asarray(keys,dtype=np.uint32),pos,g,cache))
    torch.set_rng_state(data["torch"].cpu())
    if data["cuda"]:
        torch.cuda.set_rng_state_all([x.cpu() for x in data["cuda"]])


def optimizers(bundle,config):
    params=[v for v in bundle.policy.parameters() if v.requires_grad]
    # foreach=False 避免 4 GiB 显卡上额外的批量临时缓冲。
    opt=torch.optim.AdamW(params,lr=config["learning_rate"],betas=(.9,.95),weight_decay=1e-10,foreach=False)
    sch=torch.optim.lr_scheduler.CosineAnnealingLR(opt,T_max=config["max_steps"],eta_min=config["learning_rate"]*.1)
    return opt,sch


def save(run,model,opt,sch,config,step,best,stats,probe):
    run=inside(run,PROJECT/"runs")
    name=f"step-{step:06d}"
    target=inside(run/name,run)
    require(not target.exists(),"CHECKPOINT_EXISTS")
    expert={k:v.detach().to("cpu").contiguous() for k,v in model.policy.named_parameters() if v.requires_grad}
    require(expert and all(".lm_expert." in k for k in expert), "FROZEN_BASE_VIOLATION")
    reserve=sum(v.numel()*v.element_size() for v in expert.values())*4+CFG["minimum_free_bytes"]
    require(shutil.disk_usage(run).free>=reserve,"LOW_DISK")
    tmp=run/(".partial-"+name+"-"+uuid.uuid4().hex[:6])
    tmp.mkdir()
    save_file(expert,str(tmp/"expert.safetensors"))
    model.pre.save_pretrained(tmp,push_to_hub=False,config_filename="policy_preprocessor.json")
    model.post.save_pretrained(tmp,push_to_hub=False,config_filename="policy_postprocessor.json")
    write(tmp/"train_stats.json",stats)
    write(tmp/"state.json",dict(id=ID,step=step,best=best,config=config,processor=processor(),
          probe=probe,base_path=str(model.source),base_sha256=config["base_sha256"],**LOCK))
    torch.save(dict(optimizer=opt.state_dict(),scheduler=sch.state_dict(),rng=snapshot_rng(model.device)),
               tmp/"training_state.pt")
    write(tmp/"hashes.json",bundle_files(tmp))
    tmp.rename(target)
    pointer=dict(checkpoint=name,step=step,hashes_sha256=sha(target/"hashes.json"))
    write(run/"last.json",pointer)
    if best and best["step"]==step:
        write(run/"best.json",pointer)
    if step==config["max_steps"]:
        write(run/"final.json",pointer)
    return target


def checked_path(path):
    folder=inside(path,PROJECT/"runs")
    if folder.suffix==".json":
        ref=read(folder)
        folder=inside(folder.parent/ref["checkpoint"],folder.parent)
        require(sha(folder/"hashes.json")==ref["hashes_sha256"],"LINK_DIGEST")
    require(folder.name.startswith("step-") and read(folder/"hashes.json")==bundle_files(folder),
            "CHECKPOINT_INTEGRITY")
    state=read(folder/"state.json")
    require(state["id"]==ID and state["processor"]==processor() and state["action_adapter"]=="LOCKED"
            and folder.name==f"step-{state['step']:06d}", "CHECKPOINT_PROFILE")
    return folder,state


def load(path,device,*,resume=False,expected=None):
    from lerobot.policies.factory import make_pre_post_processors
    folder,state=checked_path(path)
    if expected is not None:
        require(state["config"]==expected,"RESUME_PLAN_CHANGED")
    base=Path(state["base_path"])
    require(sha(base/"model.safetensors")==state["base_sha256"],"BASE_WEIGHT_CHANGED")
    fp32=state["config"]["kind"]=="TRAIN_LOCAL" or state["config"].get("fp32",False)
    bundle=local_policy(base,device,stats=read(folder/"train_stats.json"),expert_only=True,fp32=fp32)
    # 直接加载保存的两条处理管线（包括其 tokenizer 工件和归一化状态）。
    bundle.pre,bundle.post=make_pre_post_processors(bundle.policy.config,str(folder),
        preprocessor_overrides={"device_processor":{"device":device}},
        postprocessor_overrides={"device_processor":{"device":"cpu"}})
    weights=load_file(str(folder/"expert.safetensors"),device="cpu")
    actual={n:p for n,p in bundle.policy.named_parameters() if p.requires_grad}
    require(set(weights)==set(actual),"EXPERT_KEYS")
    with torch.no_grad():
        for n,tensor in weights.items():
            require(tensor.shape==actual[n].shape and tensor.dtype==actual[n].dtype and
                    torch.isfinite(tensor).all(), "EXPERT_STATE")
            actual[n].copy_(tensor)
    del weights
    if not resume:
        return bundle,state
    opt,sch=optimizers(bundle,state["config"])
    saved=torch.load(folder/"training_state.pt",map_location="cpu",weights_only=True)
    opt.load_state_dict(saved["optimizer"])
    sch.load_state_dict(saved["scheduler"])
    restore_rng(saved["rng"])
    return bundle,state,opt,sch
