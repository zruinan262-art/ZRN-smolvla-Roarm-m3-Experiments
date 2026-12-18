"""静态实测导出。原始传输、图像、派生数据、软件证据独立保存。"""
from joint import (read,put,create,sha,ID,REAL,SYN,RESTRICT,MS,COUNT,require,
                   Model,ACTIVE_XYWH,hz,WIRE,PERIOD,status_line,safety)
from pair import slots
from desk08 import replay
import numpy as np
import csv,io,json,hashlib

def jsonl(output,rows):
    create(output,b"".join((json.dumps(r,ensure_ascii=False,allow_nan=False,separators=(",",":"))+"\n").encode() for r in rows))

def distribution(values):
    if not len(values):
        return None
    x=np.asarray(values,dtype=float)
    return dict(mean=float(np.mean(x)),min=float(np.min(x)),p50=float(np.median(x)),p95=float(np.percentile(x,95)),
                max=float(np.max(x)),std=float(np.std(x)))

def describe(log,frames,table):
    probe=next((r for r in log['requests'] if r['slot'] is None),None)
    req=[r for r in log["requests"] if r["slot"] is not None and r["tx_bytes"]==len(WIRE)]
    a,b=log["start_ns"],log["stop_ns"]
    rows=[r["decoded"] for r in req if r["valid"] and a<=r["rx_ns"]<b]
    rx=[r["rx_ns"] for r in rows]
    tx=[r["tx_ns"] for r in req]
    cam=[s["camera"]["camera_ns"] for s in table if s["camera"]]
    gaps=[s["host_gap_ms"] for s in table if s["host_gap_ms"] is not None]
    intervals=np.diff(rx)/MS
    count={str(ms):sum(t<=ms for t in gaps) for ms in (10,25,50)}
    # 同时给出计划 100 槽和实际图像数两个分母。未启动时不产生 0% 的虚构测试结果。
    stats=dict(id=ID,kind=log["kind"],**RESTRICT,opened=log["opened"],closed=log["closed"],
       opens=log["attempts"],closes=log["closes"],reason=log["reason"],rx06=probe,rx06_pass=log["rx06_pass"],
       rx07_complete=log["rx07_complete"],queries=log["completed_writes"],write_calls=log["write_calls"],
       tx_bytes=log["tx_bytes"],rx_bytes=log["rx"]["n_bytes"],start_ns=a,stop_ns=b,
       duration_ms=None if a is None else (b-a)/MS,burst_sent=len(req),burst_valid=len(rows),
       burst_replies=sum(r["valid"] for r in req),late_replies=sum(r["valid"] and r["rx_ns"]>=b for r in req),
       skipped=log["skipped"],tx_hz=hz(tx),rx_hz=hz(rx),loss_pct=None if not req else
       100*(len(req)-sum(r["valid"] for r in req))/len(req),missing_slots=COUNT-len(rows) if a is not None else None,
       tx_intervals_ms=distribution(np.diff(tx)/MS),rx_intervals_ms=distribution(intervals),
       abs_jitter_ms=distribution(abs(intervals-100)),tx_lateness_ms=distribution([(r["tx_ns"]-r["due_ns"])/MS for r in req]),
       latency_ms=distribution([r["latency_ms"] for r in rows]),joint_variation=[],load_stats=[],
       volts=distribution([r["volts"] for r in rows]),torque_all_on=all(r["torque"]==[1]*6 for r in rows) if rows else None,
       current=None,temperature=None,axis_freshness=None,axis_hz=None,
       source_hz=hz([f["camera_ns"] for f in frames]),source_frames=len(frames),
       source_seq_gaps=(frames[-1]["seq"]-frames[0]["seq"]+1-len(frames)) if frames else None,
       frames=len(cam),sample_hz=hz(cam),camera_interval_ms=distribution(np.diff(cam)/MS),
       camera_off_grid=sum(abs(s["camera_grid_ms"])>15 for s in table if s["camera"]),
       gap_ms=distribution(gaps),pairs=count,pct_planned={k:v*100/COUNT if a is not None else None for k,v in count.items()},
       pct_captured={k:v*100/len(cam) if cam else None for k,v in count.items()},
       on_grid_pairs=sum(s["host_gap_ms"] is not None and abs(s["camera_grid_ms"])<=15 for s in table),
       physical_pairs_verified=0)
    for j in range(6):
        angles=[s["q_deg"][j] for s in rows]
        if angles:
            stats["joint_variation"].append(dict(axis=j+1,deg=distribution(angles),span_deg=max(angles)-min(angles),
                span_rad=float(np.deg2rad(max(angles)-min(angles)))))
            stats["load_stats"].append(distribution([r["loads"][j] for r in rows]))
    return stats

def csvfile(path,log):
    stream=io.StringIO()
    keys=['kind','phase','index','slot','valid','tx_ns','write_end_ns','rx_ns','tx_utc_ns','rx_utc_ns','latency_ms']
    sets=[("q","rad"),("q_deg","deg"),("loads","load"),("torque","torque")]
    fields=keys+[f"J{i}_{unit}" for name,unit in sets for i in range(1,7)]+["g_wire_rad","g_wire_deg","x_mm","y_mm","z_mm","tilt_rad","volts","action","training_eligible"]
    w=csv.DictWriter(stream,fieldnames=fields)
    w.writeheader()
    for r in log["requests"]:
        item={k:r.get(k) for k in keys}
        item.update(kind=log["kind"],training_eligible=False)
        p=r.get("decoded")
        if p is not None:
            for key,unit in sets:
                for i,v in enumerate(p[key],1):
                    item[f"J{i}_{unit}"]=v
            item.update(zip(("x_mm","y_mm","z_mm"),p["xyz_mm"]))
            item.update(g_wire_rad=p["wire_rad"][5],g_wire_deg=p["wire_deg"][5],tilt_rad=p["tilt"],volts=p["volts"])
        w.writerow(item)
    create(path,stream.getvalue().encode("utf-8-sig"))

def save_native(folder,trial,buffer,geometry,align,guard):
    """结束后第一时间写入开关凭据、原始串口块和源帧，分析步骤不再需要硬件。"""
    log=trial.receipt
    put(folder/"receiver.json",log)
    create(folder/"tx.bin",bytes(trial.tx))
    raw=bytes(trial.raw)
    if raw:
        from rx04_once import save_payload
        put(folder/"rx-proof.json",save_payload(folder,"rx",raw))
    # 结构经过白名单验证的反馈按字节保存，未知行仅保留在用户绑定的 DPAPI 保护文件。
    lines=bytearray()
    for r in log["requests"]:
        if "decoded" in r:
            p=r["rx_offset"]
            lines.extend(raw[p:p+r["rx_length"]])
    create(folder/"T1051.jsonl",bytes(lines))
    put(folder/"model.json",geometry)
    put(folder/"clock.json",align)
    put(folder/"guard.json",guard)
    frames=[v for v in buffer.frames if log["start_ns"]<=v["camera_ns"]<log["stop_ns"]]
    put(folder/"camera.json",frames)
    # 额外源帧保留在独立目录以便对缺失和选帧作独立复核，不混入 10 Hz 数据。
    (folder/"source").mkdir()
    for f in frames:
        create(folder/"source"/f'{f["seq"]:06}.jpg',buffer.raw[f["seq"]])
    return len(frames)

def derived(source,out):
    """只在 WSL 离线运行。不会创建硬件对象。"""
    import cv2
    cv2.setNumThreads(1)
    log=read(source/"receiver.json")
    frames=read(source/"camera.json")
    data=slots(log,frames)
    stats=describe(log,frames,data)
    (out/"images").mkdir()
    (out/"roi").mkdir()
    x,y,w,h=ACTIVE_XYWH
    for s in data:
        f=s["camera"]
        if not f:
            continue
        payload=(source/"source"/f'{f["seq"]:06}.jpg').read_bytes()
        require(len(payload)==f["n"] and payload.startswith(b"\xff\xd8"),"IMAGE_BYTES")
        img=cv2.imdecode(np.frombuffer(payload,np.uint8),cv2.IMREAD_COLOR)
        require(img is not None and img.shape==(1080,1920,3),"IMAGE_DECODE")
        ok,roi=cv2.imencode(".jpg",img[y:y+h,x:x+w],[cv2.IMWRITE_JPEG_QUALITY,93])
        require(ok,"ROI_ENCODE")
        create(out/s["image"],payload)
        create(out/s["roi"],roi.tobytes())
        s["image_sha256"]=hashlib.sha256(payload).hexdigest()
        s["roi_xywh"]=list(ACTIVE_XYWH)
    jsonl(out/"sync.jsonl",data)
    put(out/"stats.json",stats)
    csvfile(out/"joints.csv",log)
    create(out/"review.html",replay(stats,data,out,Model(read(source/"model.json"))))
    return stats,data,log
