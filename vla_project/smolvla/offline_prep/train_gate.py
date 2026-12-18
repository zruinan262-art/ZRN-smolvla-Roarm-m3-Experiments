"""001.4 训练许可、数据血缘和预算检查。OFFLINE_PREP 不会获取授权或调用优化器。"""
from __future__ import annotations

from pathlib import Path
import re
import shutil

from common import BASE, ID, PROJECT, MANIFEST, OUT, LOCK, TASK, read, sha, write, inside
from intake import safe_id
from protocol import CFG, REAL, SYN, require, processor

BASE_ID="lerobot/smolvla_base"
TRANSFER="polrolnik2/smolvla_roarm_m3_candy_pick_place"
BASE_META=read(BASE/"manifests/lerobot--smolvla_base.json")
DEFAULT=BASE/"models/smolvla_base"/BASE_META["sha"]
SOURCES={
    BASE_ID:(DEFAULT,next(x["lfs"]["sha256"] for x in BASE_META["siblings"] if x["rfilename"]=="model.safetensors")),
    TRANSFER:(BASE/"models/smolvla_roarm_m3_candy_pick_place/e5c7ba30120e9607d23d64481b8ee7eee8fcf43a",
              "ae2d7b480e9ee6b2b174c9ac7f9fc8dd91f32e55221e0be97a01a56fa812f3d6")}
REQUIRED={x["rfilename"]:x["size"] for x in BASE_META["siblings"] if
          x["rfilename"].startswith("policy_") or x["rfilename"] in ("model.safetensors","config.json")}
TEMPLATE=Path(__file__).with_name("trial.template.json")
TRAIN_RUNS=PROJECT/"runs/TRAIN_LOCAL"


def missing_base():
    return {k:n for k,n in REQUIRED.items() if not (DEFAULT/k).is_file() or (DEFAULT/k).stat().st_size!=n}


def check_plan(plan, *,authorized=True):
    require(set(plan)==set(read(TEMPLATE)) and plan["schema"]=="m3s.train.v1" and
            plan["kind"]=="TRAIN_LOCAL","PLAN_FIELDS")
    if authorized:
        require(plan["updates_authorized"] is True,"NO_TRAIN_AUTHORIZATION")
    safe_id(plan["run_id"])
    safe_id(plan["version"])
    require(plan["base_id"] in SOURCES and plan["base_sha256"]==SOURCES[plan["base_id"]][1],"BASE_HASH")
    require(plan["device"] in ("cuda","cpu") and plan["workers"]==0 and plan["batch_size"]==1 and
            plan["only_expert"] is True and all(plan[k] is False for k in ("allow_amp","allow_lora","upload")),
            "UNAPPROVED_OPTION")
    for k in ("max_steps","save_every","accumulation","seed"):
        require(type(plan[k]) is int and 0<plan[k]<=999999,"BUDGET")
    require(plan["comparison_seeds"]==CFG["default_seeds"] and plan["seed"]==42 and
            plan["save_every"]<=plan["max_steps"] and 0<plan["learning_rate"]<=.001 and
            0<plan["clip_grad_norm"]<=10,"CONFIG_RANGE")
    if plan["phase"]=="trial":
        require(10<=plan["max_steps"]<=20 and plan["accumulation"]==1 and
                (plan["max_steps"]!=20 or 10%plan["save_every"]==0),"TRIAL_BUDGET")
    else:
        require(plan["phase"]=="formal" and plan["save_every"]<plan["max_steps"],"FORMAL_PLAN")
        approved=inside(plan["trial_evidence"],TRAIN_RUNS)
        proof=read(approved)
        prior=read(approved.parent/"plan.json")
        require(approved.name=="completed.json" and prior["phase"]=="trial" and
                proof["passed"] is True and proof["step"]==prior["max_steps"] and
                proof["reloaded"] and proof["parameter_change"] and proof["plan_sha256"]==sha(approved.parent/"plan.json")
                and all(prior[k]==plan[k] for k in ("version","dataset_hash","base_sha256","device")),
                "TRIAL_REQUIRED")
    require(re.fullmatch("[0-9a-f]{64}",plan["dataset_hash"]),"UNBOUND_DATASET")
    return plan


def real_dataset(config):
    """只认 CAPTURE 拆分和逐文件复读证据。单回合可转换，但不产生 READY。"""
    root=inside(PROJECT/"datasets"/REAL/safe_id(config["version"]),PROJECT/"datasets"/REAL)
    require(root.name==config["version"] and (root/"READY.json").is_file() and not (root/"REJECTED.json").exists(),
            "REAL_READY_REQUIRED")
    ready=read(root/"READY.json")
    require(ready["kind"]==REAL and ready["version"]==root.name and ready["verification_sha256"]==
            config["dataset_hash"]==sha(root/"verified.json"),"DATASET_HASH_MISMATCH")
    from verify import dataset_hashes
    doc=read(root/"verified.json")
    require(doc["id"]==ID and doc["kind"]==REAL and doc["version"]==root.name and doc["passed"] is True and
            doc["hashes"]==dataset_hashes(root),"DATASET_CHANGED")
    splits=doc["splits"]
    require(len(splits)==3 and {d["split"] for d in splits}=={"validation","train","test"} and
            all(d["episodes"]>=1 and d["frames"]>=1 for d in splits),"INDEPENDENT_SPLITS")
    grouped={}
    conv=read(root/"conversion.json")
    require(conv["kind"]==REAL and sha(inside(conv["source"],PROJECT/"raw"/REAL))==conv["plan_sha256"],"PLAN_CHANGED")
    for section in splits:
        split=section["split"]
        prov=read(root/split/"provenance.json")
        require(prov["processor"]==processor() and prov["kind"]==REAL and prov["split"]==split and
                prov["task"]==TASK and len(prov["episodes"])==section["episodes"],"BAD_DATASET")
        for ep in prov["episodes"]:
            for k in ("family","session","episode"):
                require(grouped.setdefault((k,ep[k]),split)==split,"CROSS_SPLIT_GROUP")
            raw=inside(ep["source"],PROJECT/"raw"/REAL)
            require(ep["committed_hash"]==sha(raw/"COMMITTED.json") and read(raw/"session.json")["kind"]==REAL,
                    "RAW_LINEAGE")
            for name,h in read(raw/"COMMITTED.json").items():
                require(sha(inside(raw/name,raw))==h,"RAW_CHANGED")
    return root


def validate_base(config):
    root,expected=SOURCES[config["base_id"]]
    require((root/"model.safetensors").is_file() and all((root/f).is_file() for f in REQUIRED),"LOCAL_BASE_MISSING")
    require(config["base_sha256"]==expected==sha(root/"model.safetensors"),"BASE_CHANGED")
    cfg=read(root/"config.json")
    require(cfg["input_features"][CFG["model_image_key"]]["shape"]==[3,256,256] and
            cfg["input_features"]["observation.state"]["shape"]==cfg["output_features"]["action"]["shape"]==[6]
            and cfg["chunk_size"]==50 and cfg["normalization_mapping"]==
            {"VISUAL":"IDENTITY","STATE":"MEAN_STD","ACTION":"MEAN_STD"},"MODEL_COMPATIBILITY")
    return root


def checkpoint_budget(cfg):
    # 估计专家参数、两份 AdamW 状态、处理器、写入中断余量，未包含任何模型下载。
    count=2+(cfg["max_steps"]-1)//cfg["save_every"]
    return int((count*1.3+2)*1024**3)


def offline_status():
    env=read(MANIFEST/"environment.json")
    tested=read(OUT/"preflight.json")
    if (OUT/"preflight-fp32.json").exists():
        tested=read(OUT/"preflight-fp32.json")
    plan=read(TEMPLATE)
    missing=missing_base()
    ready=sorted(str(p.parent) for p in (PROJECT/"datasets"/REAL).glob("*/READY.json"))
    free=shutil.disk_usage(PROJECT).free
    return dict(mode="OFFLINE_PREP",training_started=False,weight_updates=0,**LOCK,
        historical_gpu=env["historical_gpu"],torch=env["torch"],torch_cuda=env["torch_cuda"],
        gpu_probe=env["nvidia_smi"],parameters=tested["parameters"],estimated_trial_peak_storage_bytes=checkpoint_budget(plan),
        disk_free_bytes=free,base=str(DEFAULT),missing=missing,missing_bytes=sum(missing.values()),ready_candidates=ready,
        zero_update_diagnostic=dict(source=SYN,passed=tested["rng_restored"] and tested["probe_max_abs_delta"]<1e-6,
        transfer=TRANSFER,step=0,train_stats="synthetic only"),blockers=["NO_TRAIN_AUTHORIZATION"]+
        ([] if ready else ["REAL_READY_REQUIRED"])+([] if not missing else ["LOCAL_BASE_MISSING"])+
        ([] if env["torch_cuda"] else ["CUDA_BUILD_REQUIRED_FOR_GPU"]))


def recorded_step(run,step):
    """恢复操作在新目录上追加，通过带哈希的父记录引用既有检查点，不复制大文件。"""
    folder=inside(run,TRAIN_RUNS)
    seen=set()
    while True:
        require(folder not in seen,"ANCESTRY_LOOP")
        seen.add(folder)
        path=folder/f"step-{step:06d}"
        if path.is_dir():
            return path
        parent=read(folder/"parent.json")
        require(step<=parent["through"],"STEP_NOT_RECORDED")
        prev=inside(parent["run"],TRAIN_RUNS)
        require(sha(prev/"plan.json")==parent["plan_sha256"] and read(prev/"plan.json")==read(folder/"plan.json"),
                "PARENT_CHANGED")
        folder=prev
