"""002 · 虚拟串口收包和归档。只创建进程自有 PTY 对，不枚举、不打开任何物理串口。"""
from __future__ import annotations

import os
import select
import sys
import threading
import tty
import numpy as np
from m2 import *
from serial_audit import PassiveFramer, fake_bytes
from sampling import stats
from drag import UNLABELED

def produce(master,packets,period,begin,errors,stop):
    """另一端仅注入模拟板回包。主动查询、扭矩或运动指令均不在这个数据流中。"""
    try:
        for k,packet in enumerate(packets):
            if stop.wait(max(0,(begin+k*period-time.monotonic_ns())/NS)):
                return
            check(json.loads(packet)["T"]==1051,"RESPONSE_ONLY")
            # 同一帧拆两段，迫使接收侧处理跨读边界。此处不仿真真实 UART 带宽。
            cut=11+(31*k)%(len(packet)-20)
            for part in (packet[:cut],packet[cut:]):
                while part:
                    sent=os.write(master,part)
                    check(sent>0,"PTY_WRITE_FAULT")
                    part=part[sent:]
                if stop.wait(.001):
                    return
    except Exception as exc:
        errors.append(str(exc))


def collect(fd,deadline,n):
    """只收字节，保留精确原流和每次读取的时间。没有请求端，不写从端。"""
    check(os.isatty(fd) and os.ttyname(fd).startswith("/dev/pts/"),"VIRTUAL_TTY_ONLY")
    chunks=[];arrivals=[];stream=bytearray()
    # 收到字节后立即记时。解码、SDK 和存储均不能阻塞下一次读取。
    while len(arrivals)<n:
        wait=(deadline-time.monotonic_ns())/NS
        check(wait>0 and select.select([fd],[],[],min(2,wait))[0],"VIRTUAL_RX_TIMEOUT")
        data=os.read(fd,4096)
        rx=time.monotonic_ns()
        check(len(data)>0,"VIRTUAL_RX_CLOSED")
        offset=len(stream)
        stream.extend(data)
        complete=data.count(b"\n")
        arrivals.extend([rx]*complete)
        chunks.append(dict(kind=K,offset=offset,length=len(data),host_rx_ns=rx,complete=complete))
    decoded=PassiveFramer()
    decoded.feed(bytes(stream))
    decoded.finish()
    check(not decoded.rejected and len(decoded.samples)==n,"UNEXPECTED_FRAME")
    return bytes(stream),chunks,decoded.samples,arrivals


def bench(fps,n,states,frames):
    stride=20//fps
    seq=[k*stride for k in range(n)]
    period=NS//fps
    packets=[fake_bytes(states[i]["positions_rad"]) for i in seq]
    stop=threading.Event()
    errors=[]
    master,slave=os.openpty()
    try:
        tty.setraw(slave)
        begin=time.monotonic_ns()+100*MS
        writer=threading.Thread(target=produce,args=(master,packets,period,begin,errors,stop),daemon=True)
        writer.start()
        try:
            raw,chunks,feedback,arrivals=collect(slave,begin+n*period+2*NS,n)
        finally:
            stop.set()
            writer.join(timeout=2)
    finally:
        os.close(master)
        os.close(slave)
    check(not errors and raw==b"".join(packets),"BYTE_LOSS_OR_REORDER")
    root=RAW/("pty-async-"+str(fps))
    root.mkdir(parents=True,exist_ok=False)
    with (root/"response.bin").open("xb") as dst:
        dst.write(raw)
    lines(root/"chunks.jsonl",chunks)
    rows=[]
    for k,(i,t,y) in enumerate(zip(seq,arrivals,feedback,strict=True)):
        # 图像编号仅索引注入源，不是实机的相机曝光或状态采样时刻。
        check(not y["qualifies_as_fresh"] and y["actual_target"] is None,"NO_REAL_CLAIM")
        rows.append(dict(**y,kind=K,rx_index=k,host_rx_ns=t,generated_slot_ns=begin+k*period,
                  source_sim_frame=i,source_sim_jpeg_sha256=frames[i]["sha256"],
                  sample_clock=None,action_label=UNLABELED))
    lines(root/"received.jsonl",rows)
    names=("response.bin","chunks.jsonl","received.jsonl")
    fresh(root/"COMMITTED.json",{k:sha(root/k) for k in names})
    # 用归档的字节和分段重建，不能从生成的角度数组直接写入“回读通过”。
    raw2=(root/"response.bin").read_bytes()
    reader=PassiveFramer()
    pos=0
    for chunk in records(root/"chunks.jsonl"):
        check(chunk["offset"]==pos,"CHUNK_GAP")
        reader.feed(raw2[pos:pos+chunk["length"]])
        pos+=chunk["length"]
    reader.finish()
    check(pos==len(raw2) and reader.samples==feedback and not reader.rejected and records(root/"received.jsonl")==rows,
          "SERIAL_READBACK")
    baseline=records(subpath(P/"raw"/K/"drag",read(OUT/"drag.json")["episode"])/"virtual_feedback.jsonl")
    delta=max(max(abs(a-b) for a,b in zip(y["angles"],baseline[i]["state_rad"])) for y,i in zip(feedback,seq))
    intervals=np.diff(arrivals)
    check(delta<6e-8 and np.all(intervals>=0),"SERIAL_ROUNDTRIP")
    return dict(**FLAGS,mode="LOCAL_PTY_RECEIVE_ONLY",fps_requested=fps,frames=n,chunks=len(chunks),bytes=len(raw2),
      pressure_source="virtual fixture, two writes per line",source_bytes_identical=True,
      original_stream_sha256=sha(root/"response.bin"),manifest=sha(root/"COMMITTED.json"),
      host_arrival_hz=round((n-1)*NS/(arrivals[-1]-arrivals[0]),5),
      late_interval_count=int(np.sum(abs(intervals-period)>.15*period)),
      multiple_lines_per_read=sum(x["complete"]>1 for x in chunks),
      rx_interval_ms=stats((intervals/MS).tolist()),rx_abs_jitter_ms=stats((abs(intervals-period)/MS).tolist()),
      host_schedule_to_line_ms=stats([(v-begin-k*period)/MS for k,v in enumerate(arrivals)]),
      max_serial_format_delta_rad=delta,fresh_axes_proven=0,host_to_device_requests=0,
      expected_packets_missing=0,device_latency_ms=None,actual_target_rows=0,
      camera_pairing="SOURCE_SIM_INDEX_ONLY",real_capture_authorized=False)


def main():
    check(len(sys.argv)==1,"NO_PORT_OPTION")
    raw=read(EP/"COMMITTED.json")
    check(all(sha(EP/k)==raw[k] for k in ("states.jsonl","frames.jsonl")),"SOURCE_CHANGED")
    states,frames=records(EP/"states.jsonl"),records(EP/"frames.jsonl")
    check(len(states)==len(frames)==526 and all(x["kind"]==K and x["source"]=="VIRTUAL_ENCODERS" for x in states),
          "VIRTUAL_SOURCE")
    out=[]
    ready=PassiveFramer()
    t=time.monotonic_ns()
    ready.feed(fake_bytes(states[0]["positions_rad"]))
    prepare_ms=round((time.monotonic_ns()-t)/MS,4)
    check(len(ready.samples)==1,"GETTER_PREPARE")
    for rate,n in ((20,526),(10,100)):
        guard_free()
        result=bench(rate,n,states,frames)
        out.append(result)
        print("PASS PTY",rate,n,result["host_arrival_hz"],result["rx_abs_jitter_ms"],flush=True)
    fresh(OUT/"pty-async.json",dict(**FLAGS,id=ID+".4/DRAG-J.1",benchmarks=out,physical_port_opened=False,
                   prepare_ms=prepare_ms,decode_after_receive=True,
                   transport_verified=False,action_label=UNLABELED))

if __name__=="__main__":
    main()
