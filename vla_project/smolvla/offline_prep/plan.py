"""001.3/4 生成不可覆盖的转换清单或本地预算清单，不创建模型、不更新权重。"""
from __future__ import annotations

import argparse
from pathlib import Path
import shutil

from common import PROJECT,read,write,sha,inside
from intake import safe_id
from protocol import REAL,require
from train_gate import (BASE_ID,TRANSFER,SOURCES,TRAIN_RUNS,TEMPLATE,real_dataset,
                        check_plan,validate_base,checkpoint_budget)


def dataset_plan(version,entries):
    """只登记已通过质检的实体原件。后续 converter 再次验证哈希和跨分区来源。"""
    safe_id(version)
    path=inside(PROJECT/"raw"/REAL/"plans"/(version+".json"),PROJECT/"raw"/REAL)
    require(not path.exists() and not (PROJECT/"datasets"/REAL/version).exists(),"VERSION_EXISTS")
    selected=[]
    for split,files in entries:
        for folder in files:
            root=inside(folder,PROJECT/"raw"/REAL)
            meta=read(root/"session.json")
            require(meta["kind"]==REAL and (root/"COMMITTED.json").is_file() and meta["status"]=="CLOSED"
                    and meta["outcome"]=="SUCCESS" and not meta["failure"],"UNACCEPTED_RAW")
            approved=PROJECT/"reports"/safe_id(meta["run_id"])/"accepted"/(safe_id(root.name)+".json")
            require(approved.is_file(),"MISSING_ACCEPTANCE")
            result=read(approved)
            require(result["passed"] is True and result["raw"]==str(root) and
                    result["manifest_sha256"]==sha(root/"COMMITTED.json"),"UNACCEPTED_RAW")
            selected.append(dict(split=split,path=str(root)))
    require(any(e["split"]=="train" for e in selected) and len({e["path"] for e in selected})==len(selected),
            "NO_TRAIN_OR_DUPLICATE")
    write(path,dict(version_note="single front S absolute rad",kind=REAL,id=version,entries=selected))
    return path


def local_plan(args):
    cfg=read(TEMPLATE)
    root=inside(PROJECT/"datasets"/REAL/safe_id(args.version),PROJECT/"datasets"/REAL)
    require((root/"READY.json").exists(),"REAL_READY_REQUIRED")
    cfg.update(version=args.version,run_id=safe_id(args.name),dataset_hash=sha(root/"verified.json"),device=args.device,
               base_id=args.base,base_sha256=SOURCES[args.base][1],max_steps=args.steps,save_every=args.save_every,
               phase=args.phase,trial_evidence=str(inside(args.trial_evidence,TRAIN_RUNS)) if args.trial_evidence else "",
               accumulation=args.accumulation,updates_authorized=args.mode=="TRAIN_LOCAL")
    path=PROJECT/"manifests"/cfg["run_id"]/"plan.json"
    require(not path.exists() and not (TRAIN_RUNS/cfg["run_id"]).exists(),"RUN_EXISTS")
    check_plan(cfg)
    real_dataset(cfg)
    validate_base(cfg)
    require(shutil.disk_usage(PROJECT).free>=checkpoint_budget(cfg),"LOW_DISK")
    if args.device=="cuda":
        import torch
        require(torch.version.cuda is not None,"NO_CUDA_NO_FALLBACK")
    write(path,cfg)
    return path


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest="cmd",required=True)
    ds=sub.add_parser("dataset")
    ds.add_argument("--version",required=True)
    for k in ("train","validation","test"):
        ds.add_argument("--"+k,nargs="+",type=Path,default=[],required=k=="train")
    tr=sub.add_parser("training")
    tr.add_argument("--mode",choices=["TRAIN_LOCAL"],required=True)
    tr.add_argument("--phase",choices=["trial","formal"],required=True)
    tr.add_argument("--base",choices=[BASE_ID,TRANSFER],default=BASE_ID)
    tr.add_argument("--version",required=True)
    tr.add_argument("--name",required=True)
    tr.add_argument("--steps",type=int,required=True)
    tr.add_argument("--save-every",type=int,required=True)
    tr.add_argument("--accumulation",type=int,default=1)
    tr.add_argument("--device",choices=["cuda","cpu"],required=True)
    tr.add_argument("--trial-evidence",type=Path)
    args=parser.parse_args()
    if args.cmd=="dataset":
        path=dataset_plan(args.version,[(k,getattr(args,k)) for k in ("train","validation","test")])
    else:
        path=local_plan(args)
    print(path)
    print("SHA256",sha(path))


if __name__=="__main__":
    main()
