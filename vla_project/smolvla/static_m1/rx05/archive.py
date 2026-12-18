"""F 盘观测归档及独立回读。保存 100 时段，包括漏帧与提前结束的空位。"""
import csv
import io
import json
from timeline import (ID, REAL, SYN, SITE, COUNT, PERIOD, GUARD, Model, read, put, create, sha, need,
                      timestamped_grid)
from dashboard import playback
import jpeg_transport as jpeg


def deliver(folder,record,grid,states,signals):
    need(folder.resolve().is_relative_to(SITE.resolve()) and not (folder/"manifest.json").exists(),"STORE")
    need(record["kind"]==grid.kind and record["id"]==ID,"TRACE")
    start,stop=record["begin_ns"],record["end_ns"]
    if start is None:
        # 身份或 DCB 预检未通过时不生成虚构的相机时间。
        need(not grid.all and not states,"EMPTY")
        return
    grid.commit()
    ok=record["full_window"] and not record["faults"] and record["closed"]
    need(grid.start==start and not any(x["mono_ns"]>=stop for x in grid.all),"END_TIME")
    summary=timestamped_grid(grid.kind,grid.clock,start,stop,grid.all,states,ended=ok,
                            reason=next(iter(record["faults"]),None))
    expected={s["slot"]:s["camera_seq"] for s in summary["slots"] if s["camera_seq"] is not None}
    need(grid.saved==expected,"SELECTION_MISMATCH")
    put(folder/"camera.json",grid.all)
    put(folder/"feedback.json",states)
    put(folder/"window.json",summary)
    buf=io.StringIO()
    cols=list(summary["slots"][0])+["J1_rad","J2_rad","J3_rad","J4_rad","J5_rad","J6_open_rad","g_wire_rad","volts"]
    writer=csv.DictWriter(buf,fieldnames=cols)
    writer.writeheader()
    for v in summary["slots"]:
        item=v.copy()
        if v["rx_index"] is not None:
            s=states[v["rx_index"]]
            item.update(zip(cols[-8:-2],s["q"]))
            item.update(g_wire_rad=s["wire_rad"][5],volts=s["volts"])
        writer.writerow(item)
    create(folder/"timeline.csv",buf.getvalue().encode())
    put(folder/"receiver.json",record)
    put(folder/"model.json",signals)
    manifest={str(p.relative_to(folder).as_posix()):sha(p) for p in sorted(folder.rglob("*"))
              if p.is_file() and p.name not in ("current.json","current.writing","events.jsonl")}
    put(folder/"manifest.json",dict(id=ID,kind=grid.kind,files=manifest,**GUARD))


def readback(folder,*,build=False):
    """从封存的文件重新求值，完整解码 JPEG，并与 CSV 及原始时刻交叉核对。"""
    manifest=read(folder/"manifest.json")
    for key,digest in manifest["files"].items():
        path=folder/key
        need(path.resolve().is_relative_to(folder.resolve()) and sha(path)==digest,"ARTIFACT_HASH")
    report=read(folder/"window.json")
    states=read(folder/"feedback.json")
    frames=read(folder/"camera.json")
    receipt=read(folder/"receiver.json")
    need(manifest["kind"]==receipt["kind"]==report["kind"] and
         receipt["application_tx_bytes"]==receipt["application_commands"]==0 and not receipt["reconnect_allowed"]
         and not report["training_eligible"] and report["physical_sync_ms"] is None,"SCOPE")
    again=timestamped_grid(report["kind"],report["clock"],report["start_ns"],report["stop_ns"],frames,
                           states,ended=report["full_window"],reason=report["reason"])
    need(again==report and report["start_ns"]==receipt["begin_ns"] and report["stop_ns"]==receipt["end_ns"],"WINDOW")
    table=list(csv.DictReader((folder/"timeline.csv").read_text().splitlines()))
    need(len(table)==COUNT,"TABLE")
    images={}
    previous=-1
    for k,(row,slot) in enumerate(zip(table,report["slots"])):
        need(int(row["slot"])==k and not row["action"] and not row["sync_ms"],"INDEX")
        c=slot["camera_ns"]
        candidates=[a for a in frames if (a["mono_ns"]-report["start_ns"])//PERIOD==k]
        if c is None:
            need(not candidates and not row["camera_ns"] and slot["rx_index"] is None,"GAP")
            continue
        best=min(candidates,key=lambda v:abs(v["mono_ns"]-slot["center_ns"]))
        need(c==best["mono_ns"]==int(row["camera_ns"]),"SELECTION")
        if slot["rx_index"] is not None:
            j=slot["rx_index"]
            actual=states[j]
            need(previous<j and int(row["rx_ns"])==actual["rx_ns"] and
                 not actual["coalesced"] and 0<=c-actual["rx_ns"]<=50_000_000 and
                 float(row["arrival_ms"])==(c-actual["rx_ns"])/1e6 and
                 [float(row[key]) for key in ("J1_rad","J2_rad","J3_rad","J4_rad","J5_rad","J6_open_rad")]==actual["q"],
                 "ARRIVAL")
            previous=j
        else:
            need(not row["rx_ns"] and not row["J1_rad"],"NO_FILL")
        payload,meta=jpeg.read_packet(folder/"frames"/f"{k:04}.jpgbox")
        need(meta==dict(**best,slot=k,session=folder.name) and
             jpeg.decode_jpeg(payload).shape==(1080,1920,3),"PACKET")
        images[k]=payload
    need(len(images)==len(list((folder/"frames").glob("*.jpgbox")))==report["saved_frames"],"COUNT")
    if build:
        create(folder/"review.html",playback(report,states,Model(read(folder/"model.json")),images))
    return {k:v for k,v in report.items() if k!="slots"}


if __name__=="__main__":
    # 此入口只回读将来的实机归档，不能启动采集。
    target=SITE/"one-passive-observation/data"
    need((target/"manifest.json").is_file(),"NO_POWERED_ARCHIVE")
    need(read(target/"manifest.json")["kind"]==REAL,"REAL_ONLY")
    print(json.dumps(readback(target,build=not (target/"review.html").exists()),ensure_ascii=False))
