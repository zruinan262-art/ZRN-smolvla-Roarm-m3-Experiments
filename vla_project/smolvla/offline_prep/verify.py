"""001.3 独立进程全量校验 MP4、Parquet、LeRobot 索引与原始回合。无联网回退。"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import random

import av
import cv2
import numpy as np
import pyarrow.parquet as pq

from audit import limits
from common import ID, PROJECT, NAMES, LOCK, TASK, STATE, FRONT, read, sha, write, jpeg, inside
from protocol import SYN, REAL, require, processor, rgb
from intake import inspect_episode, split_guard


def rows_in(dir_path):
    for file in sorted(dir_path.rglob("*.parquet")):
        yield from pq.read_table(file).to_pylist()


def dataset_hashes(root):
    # 只对本版本必要文件取摘要，排除库自行生成的 Arrow 缓存和本验证输出。
    files=[root/"conversion.json"]
    for part in read(root/"conversion.json")["splits"]:
        directory=inside(root/part,root)
        files.append(directory/"provenance.json")
        for name in ("timing","meta","videos","data"):
            files.extend(p for p in sorted((directory/name).rglob("*")) if p.suffix in (".json",".mp4",".parquet"))
    return {str(f.relative_to(root)):sha(inside(f,root)) for f in files}


def decode_episode(folder,info,ep):
    """根据官方 episode 偏移实际解码。使用 PTS 以及同分片下一回合边界，不依赖文件名猜编号。"""
    key="videos/"+FRONT
    video=folder/info["video_path"].format(video_key=FRONT,chunk_index=ep[key+"/chunk_index"],
                                          file_index=ep[key+"/file_index"])
    start=ep[key+"/from_timestamp"]
    length=ep["length"]
    with av.open(str(inside(video,folder))) as reader:
        stream=reader.streams.video[0]
        reader.seek(max(0,int(start/float(stream.time_base))),stream=stream,backward=True)
        n=0
        for frame in reader.decode(video=0):
            t=float(frame.pts*frame.time_base)-start
            if t < -.0005:
                continue
            if n==length:
                break
            require(abs(t-n/info["fps"])<=.0005,"VIDEO_PTS")
            yield t,frame.to_ndarray(format="rgb24")
            n+=1
        require(n==length,"TRUNCATED_MP4")


def native_data(path, chunk=50):
    from lerobot.datasets.lerobot_dataset import LeRobotDataset
    prov=read(path/"provenance.json")
    return LeRobotDataset(prov["repo_id"],root=path,video_backend="pyav",download_videos=False,
                 delta_timestamps={"action":[i/prov["fps"] for i in range(chunk)]})


def read_split(folder,kind):
    manifest=read(folder/"provenance.json")
    info=read(folder/"meta/info.json")
    fps=info["fps"]
    require(manifest["id"]==ID and manifest["kind"]==kind and manifest["task"]==TASK and
            manifest["processor"]==processor() and manifest["split"]==folder.name and manifest["fps"]==fps,"PROVENANCE")
    require(info["codebase_version"]=="v3.0" and info["features"][FRONT]["shape"]==[256,256,3] and
            info["features"][FRONT]["dtype"]=="video","FEATURES")
    for field in (STATE,"action"):
        feature=info["features"][field]
        require(feature["shape"]==[6] and feature["dtype"]=="float32" and feature["names"]==NAMES,"AXES")
    episodes=sorted(rows_in(folder/"meta/episodes"),key=lambda row:row["episode_index"])
    rows=sorted(rows_in(folder/"data"),key=lambda row:row["index"])
    require(len(rows)==info["total_frames"] and len(episodes)==info["total_episodes"]==len(manifest["episodes"]),
            "COUNTS")
    require([row["index"] for row in rows]==list(range(len(rows))) and
            len({(row["episode_index"],row["frame_index"]) for row in rows})==len(rows),"DUPLICATE_ROW")
    # 按索引兼容 tasks.parquet 中 Pandas 的命名索引。每个原生样本另作 task 字符串复核。
    tasks=pq.read_table(folder/"meta/tasks.parquet").to_pylist()
    require(len(tasks)==1 and TASK in tasks[0].values(),"TASK_TABLE")
    stats=read(folder/"meta/stats.json")
    arrays={k:np.asarray([row[k] for row in rows],np.float32) for k in (STATE,"action")}
    lo,hi=limits()
    err={}
    for k,values in arrays.items():
        require(np.isfinite(values).all() and values.shape==(len(rows),6) and
                ((values>=lo)&(values<=hi)).all(),"NONFINITE_OR_RANGE")
        mean,std=[np.asarray(stats[k][n]) for n in ("mean","std")]
        # 该快照用 float32 的 E[x²]-E[x]²，低方差关节会有消差。交叉验证两个矩及标准差。
        ref=values.astype(np.float64)
        require(np.allclose(mean,ref.mean(0),atol=2e-5) and np.all(std>=0) and
                np.allclose(std**2+mean**2,(ref**2).mean(0),rtol=2e-5,atol=1e-7) and
                np.allclose(std,ref.std(0),rtol=1e-3,atol=2e-5),"NORMALIZATION_STATS")
        err[k]=float(abs(((values-mean)/(std+1e-8))*(std+1e-8)+mean-values).max())
        require(err[k]<1e-5,"NORMALIZATION_ROUNDTRIP")
    ds=native_data(folder)
    require(len(ds)==len(rows),"READER_COUNTS")
    # 逐分片独立计数，不能把最后一个视频多出的帧漏掉。
    total_video=0
    for v in sorted((folder/"videos").rglob("*.mp4")):
        with av.open(str(v)) as src:
            total_video+=sum(1 for _ in src.decode(video=0))
    require(total_video==len(rows),"MP4_COUNTS")
    pairs=[]
    checked=[]
    mae=[]
    delta=[]
    rng=random.Random(42)
    offset=0
    for i,(ep,entry) in enumerate(zip(episodes,manifest["episodes"],strict=True)):
        n=entry["frames"]
        require(ep["episode_index"]==i and ep["dataset_from_index"]==offset and
                ep["dataset_to_index"]==offset+n and ep["length"]==n,"EPISODE_BOUNDARY")
        raw=inspect_episode(inside(entry["source"],PROJECT/"raw"/kind))
        pairs.append((folder.name,raw))
        require(raw["manifest_sha256"]==entry["committed_hash"] and raw["meta"]["kind"]==kind and
                raw["meta"]["markers"]==entry["markers"] and raw["meta"]["episode"]==entry["episode"],"RAW_LINEAGE")
        timing=folder/"timing"/(entry["episode"]+".json")
        require(sha(timing)==entry["timing_sha256"] and read(timing)["timeline"]==raw["timeline"],"TIMING_SIDECAR")
        video=decode_episode(folder,info,ep)
        keyframes=sorted({0,n-1,entry["markers"]["close"],entry["markers"]["release"],
                          rng.randrange(n),rng.randrange(n), max(0,n-15)})
        with (Path(raw["root"])/"frames.mjpg").open("rb") as src:
            for k,((ts,img),original) in enumerate(zip(video,raw["timeline"],strict=True)):
                row=rows[offset+k]
                require((row["episode_index"],row["frame_index"],row["task_index"])==(i,k,0)
                        and abs(row["timestamp"]-k/fps)<1e-4,"ROW_OR_TIME")
                delta.append(abs(row["timestamp"]-ts))
                for field,col in ((STATE,"state"),("action","action")):
                    require(np.array_equal(arrays[field][offset+k],raw[col][k]),"LABEL_MISMATCH")
                expected=rgb(jpeg(src,raw["frames"][original["image_index"]]))
                require(img.shape==expected.shape and img.dtype==np.uint8,"IMAGE_LAYOUT")
                a=np.abs(img.astype(np.int16)-expected).mean()
                b=np.abs(img[:,:,::-1].astype(np.int16)-expected).mean()
                require(a<10 and a<=b+.5,"RGB_CHANNEL_OR_ORDER")
                mae.append(float(a))
                if k in keyframes:
                    sample=ds[offset+k]
                    require(sample["task"]==TASK and sample[FRONT].shape==(3,256,256),"NATIVE_IMAGE_OR_TASK")
                    require(np.abs(sample[FRONT].numpy().transpose(1,2,0)*255-img).mean()<2,"NATIVE_DECODE")
                    mask=sample["action_is_pad"].numpy()
                    valid=min(50,n-k)
                    require(not mask[:valid].any() and mask[valid:].all() and
                            np.array_equal(sample["action"][:valid].numpy(),arrays["action"][offset+k:offset+k+valid]),
                            "PADDING_CROSSES_EPISODE")
                    checked.append([i,k,valid])
        offset+=n
    require(offset==len(rows),"UNASSIGNED_FRAMES")
    return dict(split=folder.name,episodes=len(episodes),frames=len(rows),video_frames=total_video,
                rgb_mae_mean=float(np.mean(mae)),rgb_mae_max=max(mae),max_pts_error_s=max(delta),
                normalized_roundtrip_max=err,keyframes_and_valid_horizon=checked),pairs


def verify(root):
    root=inside(root,PROJECT/"datasets")
    meta=read(root/"conversion.json")
    kind=meta["kind"]
    require(kind in (REAL,SYN) and root.parent==PROJECT/"datasets"/kind and root.name==meta["version"],"VERSION_PATH")
    require(meta["id"]==ID and meta["splits"] and set(meta["splits"])<={"train","validation","test"}
            and not (root/"REJECTED.json").exists(),"UNVERIFIED_VERSION")
    plan=inside(meta["source"],PROJECT/"raw"/kind)
    require(sha(plan)==meta["plan_sha256"],"PLAN_CHANGED")
    reports=[]
    entries=[]
    for split in meta["splits"]:
        report,data=read_split(root/split,kind)
        print("READBACK",split,report["frames"],report["rgb_mae_max"],flush=True)
        reports.append(report)
        entries.extend(data)
    split_guard(entries)
    require(sorted((s,e["root"]) for s,e in entries)==
            sorted((r["split"],str(Path(r["path"]).resolve())) for r in read(plan)["entries"]),"SPLIT_LINEAGE")
    info=dict(id=ID,kind=kind,version=meta["version"],splits=reports,passed=True,
              training_statistics="train/meta/stats.json only" if kind==REAL else "TEST ONLY",
              hashes=dataset_hashes(root),**LOCK)
    if (root/"verified.json").is_file():
        require(info==read(root/"verified.json"),"SEALED_DATA_CHANGED")
    else:
        write(root/"verified.json",info)
    return info


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("root",type=Path)
    cv2.setNumThreads(1)
    verify(p.parse_args().root)
