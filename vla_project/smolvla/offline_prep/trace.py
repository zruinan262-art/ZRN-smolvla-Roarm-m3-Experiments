"""001.5 固定归档图像的只读模型预检，及以后经授权的离线文本回放。"""
from __future__ import annotations

import argparse
from pathlib import Path
from time import perf_counter
from datetime import datetime, timezone
import os
import uuid

import numpy as np
from PIL import Image
import torch

from audit import limits
from common import FRONT, inside, jpeg, records, DEMO, OUT, PROJECT, NS, LOCK, TASK, SEED, STATE, JOINTS, digest, sha, read, write
from model_core import CANDY, CAM1, MASK, TOKENS, local_policy, memory, batch_of, noise_for
from protocol import rgb, processor, physical, require


def summary(values):
    return dict(p50=float(np.median(values)),p95=float(np.percentile(values,95)),count=len(values))


def trace_checks(pred, fps, elapsed, budget, domain="PRO_UNVERIFIED"):
    # 未验证跨型号映射时只给出数值筛查，绝不以限幅、插值或假设碰撞通过替代实证。
    lo,hi=limits()
    invalid=((pred<lo)|(pred>hi)).sum(axis=0)
    speeds=np.abs(np.diff(pred,axis=0))*fps
    return {"mapping":domain, "urdf_numeric_hypothesis_outside":invalid.tolist(),
            "speed_numeric_hypothesis_max":speeds.max(0).tolist(),
            "speed_above_0_1_count":(speeds>.1).sum(0).tolist(),
            "collision":"未验证，缺可靠映射及现场几何", "stop":"未验证在途停止和防坠",
            "freshness":"历史帧，无实时有效性", "over_nominal_budget":elapsed>budget,
            "decision":"REJECT_LOCKED", "clipped":False}


@torch.inference_mode()
def observe(bundle, row, destination, instruction=TASK):
    folder=DEMO/row["id"]
    obs=read(folder/"observation.json")
    old=read(folder/"prediction.json")
    require(sha(folder/"observation.json")==old["observation_sha256"] and obs["action_adapter"]=="LOCKED"
            and obs["actuator_commands"]==0 and obs["joint_names"]==JOINTS and obs["wire_state_unit"]=="rad"
            and abs(obs["host_read_delta_ns"])<=50_000_000,"SOURCE_MISMATCH")
    rawstate=obs["wire_state"]
    require(not any(rawstate[k] for k in ("overcurrent","overtemperature","voltage_alarm")), "ALARM")
    spec=dict(file=folder/"raw.jpg",sha=old["image_sha256"],obs=obs,row=row,seed=SEED,fps=20,
              training_step="N/A",mode="TRANSFER_BASELINE_ONLY",source="PRO_UNVERIFIED",
              domain="第三方 Pro 数据集数值，S 映射未知")
    return predict_trace(bundle,spec,destination,instruction)


@torch.inference_mode()
def predict_trace(bundle,spec,destination,instruction):
    cfg=bundle.policy.config
    row,obs=spec["row"],spec["obs"]
    rawstate=obs["wire_state"]
    times={}
    t0=perf_counter()
    text=instruction.strip()
    require(text and len(text)<=300 and text.isprintable(), "INSTRUCTION")
    t=perf_counter()
    times["text_ms"]=(t-t0)*1000
    buf=spec["file"].read_bytes()
    require(digest(buf)==obs["sha256"]==spec["sha"],"RAW_IMAGE")
    img=rgb(buf)
    if "decoded_rgb" in spec:
        # 验证集固定使用原生 MP4 解码效果，和训练、版本对照完全相同。
        decoded=spec["decoded_rgb"]
        require(decoded.shape==img.shape and np.abs(decoded.astype(np.float32)-img).mean()<10,"VALIDATION_RGB")
        img=decoded
    q=physical(rawstate["positions_rad"],"wire_rad")
    times["observation_ms"]=(perf_counter()-t)*1000
    t=perf_counter()
    batch=batch_of(bundle,img,q,text)
    ids=batch[TOKENS][0].tolist()
    mask=batch[MASK][0].long().tolist()
    tokenizer=next(x.input_tokenizer for x in bundle.pre.steps if hasattr(x,"input_tokenizer"))
    tokens=tokenizer.convert_ids_to_tokens(ids)
    times["tokenize_and_normalize_ms"]=(perf_counter()-t)*1000
    t=perf_counter()
    images,masks=bundle.policy.prepare_images(batch)
    require(len(images)==len(masks)==1 and bool(masks[0].all()),"MISSING_IMAGE")
    times["check_images_ms"]=(perf_counter()-t)*1000
    t=perf_counter()
    n, key=noise_for(bundle,spec["seed"])
    bundle.policy.reset()
    raw=bundle.policy.predict_action_chunk(batch, noise=n.clone())
    times["model_ms"]=(perf_counter()-t)*1000
    t=perf_counter()
    pred=bundle.post(raw.clone())
    require(raw.shape==pred.shape==(1,cfg.chunk_size,6) and torch.isfinite(pred).all() and
            torch.isfinite(raw).all(), "NONFINITE_OUTPUT")
    a=pred[0].float().cpu().numpy()
    times["unnormalize_ms"]=(perf_counter()-t)*1000
    t=perf_counter()
    fps=spec["fps"]
    budget=cfg.n_action_steps/fps
    checks=trace_checks(a,fps,t-t0,budget,spec["source"])
    times["checks_ms"]=(perf_counter()-t)*1000
    times["end_to_end_ms"]=(perf_counter()-t0)*1000
    delta=obs["host_read_delta_ns"]/1e6
    destination.mkdir(exist_ok=True,parents=True)
    # 保存用于浏览的派生图。原图以只读相对路径链接，不复制训练图像。
    Image.fromarray(img).save(destination/(row["id"]+".png"))
    result=dict(**LOCK,sample_id=row["id"],archive=str(spec["file"]),time=row["kst"],
        task=text,source="OFFLINE_PREDICTION",mode=spec["mode"],camera="front",
        checkpoint=bundle.source.name,processor=processor(),image_sha256=obs["sha256"],
        instruction_token_ids=ids, tokens=tokens, attention_mask=mask,
        raw_state=rawstate["positions_rad"], state=q.tolist(), normalized_state=batch[STATE][0].tolist(),
        input_shape=list(batch[CAM1].shape),model_image_shape=list(images[0].shape), camera_masks=[x.tolist() for x in masks],
        active_cameras=[CAM1], normalized_chunk=raw[0].tolist(),dataset_chunk=a.tolist(), output_shape=list(pred.shape),
        fps=fps,available_s=budget,chunk_size=cfg.chunk_size,n_action_steps=cfg.n_action_steps,denoising_steps=cfg.num_steps,
        noise_sha256=key,noise_shape=list(n.shape),seed=spec["seed"],checks=checks,timing=times,
        state_age_at_last_input_ms=max(0,delta), image_age_at_last_input_ms=max(0,-delta),
        state_age_basis="两份历史输入到齐时相差，不含推理；真实采样年龄未知",
        dispatch="NOT_SENT",training_step=spec["training_step"],physical_domain=spec["domain"],
        source_sequence=obs["camera"]["sample_sequence"],wall_clock_utc=datetime.now(timezone.utc).isoformat())
    result.update(spec.get("extra",{}))
    write(destination/(row["id"]+".json"),result)
    return result


def validation_trace(model,dataset,step,sample_id,task,destination,config,checkpoint):
    from compare import selected_indices
    from verify import native_data
    from protocol import REAL
    root=dataset/"validation"
    point=next((p for p in selected_indices(root) if p["sample_id"]==sample_id),None)
    require(point is not None,"VALIDATION_ONLY")
    raw=inside(point["raw_path"],PROJECT/"raw"/REAL)
    q=read(root/"timing"/(point["episode"]+".json"))["timeline"][point["frame"]]
    frame=records(raw/"frames.jsonl")[q["image_index"]]
    feedback=records(raw/"states.jsonl")[q["state_index"]]
    destination.mkdir(exist_ok=True,parents=True)
    path=destination/"raw.jpg"
    with (raw/"frames.mjpg").open("rb") as f,path.open("xb") as out:
        out.write(jpeg(f,frame))
    row=native_data(root)[point["index"]]
    require(row["task"]==TASK and np.allclose(row[STATE].numpy(),physical(feedback["positions_rad"],"wire_rad")),
            "VALIDATION_STATE")
    image=np.rint(row[FRONT].numpy().transpose(1,2,0)*255).astype(np.uint8)
    summary=dict(host_read_delta_ns=q["camera_rx_ns"]-q["state_rx_ns"],camera=frame["camera"],
                 sha256=q["image_sha256"],wire_state=feedback)
    spec=dict(file=path,sha=point["image_sha256"],obs=summary,seed=config["comparison_seeds"][0],
        fps=read(root/"meta/info.json")["fps"],row={"id":sample_id,"kst":point["phase"]+" · 帧 "+str(point["frame"])},
        decoded_rgb=image,training_step=step,mode="VALIDATION_ONLY",source="S_DOMAIN_DEPLOYMENT_UNVERIFIED",
        domain="S 绝对关节弧度，J6 开度。未验证实机映射",extra=dict(dataset_hash=config["dataset_hash"],
        checkpoint_sha256=sha(checkpoint/"hashes.json"),state_age_at_last_input_ms=q["state_age_ms"],
        image_age_at_last_input_ms=q["camera_age_ms"],state_age_basis="离线决策时的实测年龄，单位 ms",
        timing_uncertainty_ms=q["uncertainty_ms"]))
    return predict_trace(model,spec,destination,task)


def replay_requested(sample,task,dest,run=None,step=None):
    from train_gate import real_dataset,recorded_step,check_plan,TRAIN_RUNS,SOURCES,TRANSFER
    if run is None:
        require(step is None and sha(CANDY/"model.safetensors")==SOURCES[TRANSFER][1],"HISTORICAL_WEIGHT")
        samples=read(DEMO/"review/model-comparison.json")["samples"]
        row=next((r for r in samples if r["id"]==sample),None)
        require(row is not None,"UNKNOWN_SAMPLE")
        return observe(local_policy(CANDY),row,dest,task)
    from checkpoints import load
    run=inside(run,TRAIN_RUNS)
    config=check_plan(read(run/"plan.json"))
    data=real_dataset(config)
    require(type(step) is int and 0<=step<=config["max_steps"],"STEP")
    path=recorded_step(run,step)
    bundle,meta=load(path,"cpu",expected=config)
    return validation_trace(bundle,data,step,sample,task,dest,config,path)


def run_precheck():
    samples=read(DEMO/"review/model-comparison.json")["samples"]
    dest=OUT/"trace"
    t=perf_counter()
    model=local_policy(CANDY)
    load_sec=perf_counter()-t
    params=memory(model.policy)
    print("BASELINE_LOADED",load_sec,params,flush=True)
    results=[]
    for row in samples:
        path=dest/(row["id"]+".json")
        if path.exists():
            previous=read(path)
            require(previous["processor"]==processor() and previous["task"]==TASK and previous["checkpoint"]==CANDY.name
                    and previous["image_sha256"]==sha(DEMO/row["id"]/"raw.jpg"),"TRACE_VARIANT")
            results.append(previous)
        else:
            results.append(observe(model,row,dest))
        print(row["id"],results[-1]["timing"],flush=True)
    info=dict(**LOCK,source="TRANSFER_BASELINE_ONLY",task=TASK,checkpoint=str(CANDY),
              parameters=params,weight_sha256=sha(CANDY/"model.safetensors"),load_sec=load_sec,
              sample_ids=[r["sample_id"] for r in results],nominal_budget_s=results[0]["available_s"],
              latency_ms={k:summary([r["timing"][k] for r in results]) for k in results[0]["timing"]},
              input_skew_ms=summary([r["state_age_at_last_input_ms"]+r["image_age_at_last_input_ms"] for r in results]),
              dispatch_ms="NOT_SENT", actual_state_age="archived input, not live",weight_updates=0)
    write(dest/"summary.json",info)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--precheck",action="store_true",help="仅固定五组原观测的无梯度预检")
    parser.add_argument("--mode",choices=["REPLAY"])
    parser.add_argument("--sample")
    parser.add_argument("--run",type=Path)
    parser.add_argument("--step",type=int)
    parser.add_argument("--task",default=TASK)
    a=parser.parse_args()
    if a.precheck and not a.sample and a.task==TASK and not a.mode and not a.run and a.step is None:
        run_precheck()
    elif a.mode=="REPLAY" and a.sample and not a.precheck:
        dest=PROJECT/"reports"/("replay-"+uuid.uuid4().hex[:12])
        replay_requested(a.sample,a.task,dest,a.run,a.step)
        print(dest)
    else:
        parser.error("默认仅浏览。预检用 --precheck，其他指令需单独 REPLAY 授权。")
